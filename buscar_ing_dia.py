# -*- coding: utf-8 -*-

import re
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

def buscar_dia(lista_ingredientes):
    if isinstance(lista_ingredientes, str):
        lista_ingredientes = lista_ingredientes.split(",")

    # Abrimos el navegador UNA SOLA VEZ para todos los productos
    driver = webdriver.Chrome()
    wait = WebDriverWait(driver, 15)

    productos = []

    try:
        # 1. Visita inicial para aceptar cookies
        driver.get("https://www.dia.es/")
        time.sleep(3)

        for boton in driver.find_elements(By.TAG_NAME, "button"):
            if "aceptar" in boton.text.lower():
                boton.click()
                time.sleep(2)
                break

        # 2. Bucle para buscar cada ingrediente de la lista
        for ingrediente in lista_ingredientes:
            # Limpiamos espacios en blanco extra
            ingrediente = ingrediente.strip()
            if not ingrediente:
                continue
                
            print(f"\nBuscando: {ingrediente}...")

            # Volvemos a la página principal para resetear el buscador
            driver.get("https://www.dia.es/")
            time.sleep(2)

            # Localizar buscador
            buscador = None
            for campo in driver.find_elements(By.TAG_NAME, "input"):
                atributos = (
                    (campo.get_attribute("placeholder") or "") + " " +
                    (campo.get_attribute("aria-label") or "") + " " +
                    (campo.get_attribute("name") or "")
                ).lower()

                if "buscar" in atributos or "search" in atributos:
                    buscador = campo
                    break

            if buscador is None:
                print(f"Error: No se encontró el buscador para {ingrediente}")
                continue

            # Realizar la búsqueda
            buscador.clear()
            buscador.send_keys(ingrediente)
            buscador.send_keys(Keys.ENTER)

            # Esperar a que carguen los resultados (si no hay, saltamos al siguiente)
            try:
                wait.until(EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "div.search-product-card")
                ))
            except TimeoutException:
                print(f"  -> No se encontraron resultados para: {ingrediente}. Saltando...")
                continue

            time.sleep(2)

            # Patrones para identificar productos y derivados
            derivados = {
                "tomate": [r"^tomate\b", r"^salsa de tomate\b", r"^concentrado de tomate\b"],
                "patata": [r"^patata\b", r"^patatas\b"],
                "papa": [r"^papa\b", r"^papas\b"],
                "arroz": [r"^arroz\b"],
                "cebolla": [r"^cebolla\b", r"^cebollas\b"],
                "pollo": [r"^pollo\b"],
                "pimiento": [r"^pimiento\b", r"^pimientos\b"]
            }

            patrones = derivados.get(
                ingrediente.lower(),
                [r"^" + re.escape(ingrediente.lower()) + r"\b"]
            )
            patron = re.compile("|".join(patrones), re.I)

            # Obtener tarjetas de resultados
            tarjetas = driver.find_elements(By.CSS_SELECTOR, "div.search-product-card")

            url_mas_barato = None
            precio_minimo = float('inf')

            # Evaluar cuál es el más barato en la página de búsqueda
            for tarjeta in tarjetas:
                texto_tarjeta = tarjeta.text
                lineas = texto_tarjeta.split("\n")
                
                if not lineas:
                    continue
                    
                nombre_tarjeta = lineas[0].strip()

                if patron.search(nombre_tarjeta):
                    precios_match = re.findall(r"(\d+[,.]\d{2})\s*€", texto_tarjeta)
                    
                    if precios_match:
                        precio_actual = float(precios_match[0].replace(",", "."))
                        
                        if precio_actual > 0 and precio_actual < precio_minimo:
                            try:
                                enlace = tarjeta.find_element(
                                    By.CSS_SELECTOR,
                                    "a.search-product-card__product-link"
                                ).get_attribute("href")
                                
                                if enlace:
                                    precio_minimo = precio_actual
                                    url_mas_barato = enlace
                            except Exception:
                                continue

            if not url_mas_barato:
                print(f"  -> No hubo coincidencias exactas válidas para: {ingrediente}")
                continue

            # Visitar el producto más barato
            try:
                driver.get(url_mas_barato)

                wait.until(EC.presence_of_element_located((By.TAG_NAME, "h1")))

                nombre = driver.find_element(By.TAG_NAME, "h1").text.strip()

                productos.append({
                    "ingrediente_buscado": ingrediente,
                    "nombre": nombre,
                    "supermercado": "DIA",
                    "precio": precio_minimo,
                    "link": url_mas_barato
                })
                print(f"  -> ¡Añadido! {nombre} por {precio_minimo}€")

            except Exception as e:
                print(f"  -> Error al extraer detalles de {ingrediente}: {e}")

        # --- FIN DEL BUCLE ---
        return productos

    finally:
        driver.quit()


if __name__ == "__main__":
    entrada_usuario = input("Introduce los ingredientes separados por coma (ej: tomate, cebolla, pollo): ")
    lista_a_buscar = entrada_usuario.split(",")
    resultados = buscar_dia(lista_a_buscar)

    print("\n--- LISTA DE LA COMPRA FINAL ---")
    for r in resultados:
        print(f"Ingrediente: {r['nombre']} | Súper: ({r['supermercado']}) | Precio: {r['precio']:.2f} € -> Link: {r['link']}")