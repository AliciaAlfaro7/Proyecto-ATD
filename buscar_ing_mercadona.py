import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

def limpiar_precio(precio_str):
    try:
        limpio = precio_str.replace("€", "").replace(" ", "").replace(",", ".").strip()
        return float(limpio)
    except:
        return float('inf')

def es_producto_valido(ingrediente, nombre_producto):
    """
    Filtra para que el producto tenga relación directa con el ingrediente 
    y descarta procesados si buscas el producto base.
    """
    ing = ingrediente.lower()
    nom = nombre_producto.lower()
    
    # Si buscas "tomate", evitamos salsas o fritos a menos que el usuario lo escriba
    if ing == "tomate":
        if "frito" in nom or "salsa" in nom or "zero" in nom:
            return False
            
    # Comprobamos que al menos la palabra del ingrediente esté en el nombre del producto
    if ing in nom:
        return True
        
    return False

def buscar_ing_mercadona(lista_ingredientes):
    if isinstance(lista_ingredientes, str):
        lista_ingredientes = lista_ingredientes.split(",")

    resultados_totales = []
    
    driver = webdriver.Chrome()
    driver.maximize_window()
    wait = WebDriverWait(driver, 15)
    
    try:
        driver.get("https://tienda.mercadona.es")
        
        # 1. Aceptar cookies
        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(normalize-space(), 'Aceptar')]"))).click()

        # 2. Código postal
        campo_cp = wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, 'input[aria-label="Código postal"]')))
        campo_cp.click()
        campo_cp.send_keys("46005")

        # 3. Entrar
        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(normalize-space(), 'Continuar')]"))).click()
        
        time.sleep(2) 
        
        # 4. Bucle de búsqueda
        for ingrediente in lista_ingredientes:
            ingrediente = ingrediente.strip()
            if not ingrediente:
                continue
            driver.get("https://tienda.mercadona.es/")
            
            try:
                buscador = wait.until(EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, 'input[type="search"], input[placeholder*="Buscar"]')))
                
                buscador.click()
                buscador.clear()
                buscador.send_keys(ingrediente)
                buscador.send_keys(Keys.RETURN)
                
                wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.product-cell")))
                productos = driver.find_elements(By.CSS_SELECTOR, "div.product-cell")
                
                if productos:
                    mejor_producto = None
                    min_precio = float('inf')
                    
                    for p in productos:
                        nombres = p.find_elements(By.CSS_SELECTOR, 'h4[data-testid="product-cell-name"]')
                        nombre = nombres[0].get_attribute("textContent").strip() if nombres else ""

                        # Filtramos para que coincida bien (ej. tomate vs tomate frito)
                        if not es_producto_valido(ingrediente, nombre):
                            continue 

                        precios = p.find_elements(By.CSS_SELECTOR, 'p[data-testid="product-price"]')
                        precio_str = precios[0].get_attribute("textContent").strip() if precios else ""
                        precio_num = limpiar_precio(precio_str)

                        if precio_num < min_precio:
                            min_precio = precio_num
                            link_elem = p.find_elements(By.CSS_SELECTOR, 'a')
                            link = link_elem[0].get_attribute("href") if link_elem else "https://tienda.mercadona.es"

                            mejor_producto = {
                                "ingrediente_buscado": ingrediente,
                                "nombre": nombre,
                                "supermercado": "Mercadona",
                                "precio": precio_num,
                                "link": link
                            }
                    
                    if mejor_producto:
                        resultados_totales.append(mejor_producto)
                        
            except Exception:
                pass
                
    except Exception:
        pass
    finally:
        driver.quit()
        
    return resultados_totales

# --- BLOQUE INTERACTIVO CON INPUT ---
if __name__ == "__main__":
    print("--- ASISTENTE DE COMPRA COCNIAT (MERCADONA) ---")
    
    # El programa pide los ingredientes por pantalla
    entrada_usuario = input("¿Qué ingredientes necesitas? (ej: tomate, leche, arroz): ")
    
    # Separamos por comas y limpiamos posibles espacios en blanco alrededor de las palabras
    mis_ingredientes = [ing.strip() for ing in entrada_usuario.split(",") if ing.strip()]
    
    if mis_ingredientes:
        print(f"\nBuscando los mejores precios para: {mis_ingredientes}...\n")
        resultados = buscar_ing_mercadona(mis_ingredientes)
        
        print("\n--- RESULTADOS FINALES ---")
        for r in resultados:
            print(f"Ingrediente: {r['nombre']} | Súper: ({r['supermercado']}) | Precio: {r['precio']:.2f} € -> Link: {r['link']}")
    else:
        print("No has introducido ningún ingrediente válido.")