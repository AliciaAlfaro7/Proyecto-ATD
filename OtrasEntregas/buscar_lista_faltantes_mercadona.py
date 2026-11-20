
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

def buscar_ing_mercadona(lista_ingredientes):
    resultados_totales = []
    
    # 1. Configuramos el navegador
    driver = webdriver.Chrome()
    driver.maximize_window()
    wait = WebDriverWait(driver, 15)
    
    try:
        print("Abriendo Mercadona y configurando código postal...")
        driver.get("https://tienda.mercadona.es")
        
        # Aceptar cookies
        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(normalize-space(), 'Aceptar')]"))).click()

        # Código postal (usamos vuestro código postal)
        campo_cp = wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, 'input[aria-label="Código postal"]')))
        campo_cp.click()
        campo_cp.send_keys("46005")

        # Entrar
        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(normalize-space(), 'Continuar')]"))).click()
        
        time.sleep(2) # Breve pausa de seguridad
        print("¡Configuración inicial lista!")
        
    # 2. Bucle para buscar cada ingrediente de la lista
        for ingrediente in lista_ingredientes:
            print(f"Buscando en Mercadona: {ingrediente}...")
            
            # Volvemos a la home configurada para hacer la búsqueda limpia
            driver.get("https://tienda.mercadona.es/")
            
            try:
                # Buscamos la barra de búsqueda superior
                buscador = wait.until(EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, 'input[type="search"], input[placeholder*="Buscar"]')))
                
                buscador.click()
                buscador.clear()
                buscador.send_keys(ingrediente)
                buscador.send_keys(Keys.RETURN) # Pulsamos Enter
                
                # Esperamos a que carguen los productos
                wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.product-cell")))
                productos = driver.find_elements(By.CSS_SELECTOR, "div.product-cell")
                
                if productos:
                    p = productos[0] # Cogemos el primer resultado
                    
                    # Nombre
                    nombres = p.find_elements(By.CSS_SELECTOR, 'h4[data-testid="product-cell-name"]')
                    nombre = nombres[0].get_attribute("textContent").strip() if nombres else ""

                    # Precio
                    precios = p.find_elements(By.CSS_SELECTOR, 'p[data-testid="product-price"]')
                    precio = precios[0].get_attribute("textContent").strip() if precios else ""

                    # Link del producto
                    link_elem = p.find_elements(By.CSS_SELECTOR, 'a')
                    link = link_elem[0].get_attribute("href") if link_elem else "https://tienda.mercadona.es"

                    resultados_totales.append({
                        "ingrediente_buscado": ingrediente,
                        "supermercado": "Mercadona",
                        "nombre_producto": nombre,
                        "precio": precio,
                        "link": link
                    })
                    print(f" -> Encontrado: {nombre} ({precio})")
                    
            except Exception as e:
                print(f" -> No se han podido extraer resultados para '{ingrediente}'")
                
    except Exception as e:
        print(f"Hubo un error general: {e}")
    finally:
        driver.quit()
        
    return resultados_totales

# Prueba de la función con una lista de varios ingredientes
if __name__ == "__main__":
    ingredientes_faltantes = ["leche", "huevos", "arroz"]
    resultados = buscar_ing_mercadona(ingredientes_faltantes)
    
    print("\n--- RESUMEN FINAL ---")
    for r in resultados:
        print(f"Súper: {r['supermercado']} | Producto: {r['nombre_producto']} | Precio: {r['precio']} | Link: {r['link']}")