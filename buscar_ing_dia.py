# -*- coding: utf-8 -*-
"""
Created on Fri Nov 13 18:46:31 2026

@author: somos
"""

import pandas as pd
import re
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

def buscar_ingredientes(lista_ingredientes):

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
            # Limpiamos espacios en blanco extra (por si el usuario pone "tomate, pollo")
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
                    "url": url_mas_barato
                })
                print(f"  -> ¡Añadido! {nombre} por {precio_minimo}€")

            except Exception as e:
                print(f"  -> Error al extraer detalles de {ingrediente}: {e}")

        # --- FIN DEL BUCLE ---

        # Crear tabla final con TODOS los productos encontrados
        df_productos = pd.DataFrame(productos)

        if not df_productos.empty:
            
            # --- IMPRESIÓN FORMATEADA PARA CONSOLA SPYDER ---
            print("\n" + "="*120)
            print("--- LISTA DE LA COMPRA FINAL ---")
            print("="*120)
            
            # Definir anchos fijos para cada columna
            w_ing = 20
            w_nom = 40
            w_sup = 10
            w_pre = 8
            w_url = 35 # Truncaremos la URL para que no rompa la tabla en consola
            
            # Imprimir cabecera
            cabecera = f"{'INGREDIENTE':<{w_ing}} | {'NOMBRE':<{w_nom}} | {'SUPER':<{w_sup}} | {'PRECIO':<{w_pre}} | {'URL'}"
            print(cabecera)
            print("-" * 120)
            
            # Imprimir cada fila formateada
            for _, row in df_productos.iterrows():
                # Truncar textos si son más largos que el ancho asignado
                ing = str(row['ingrediente_buscado'])[:w_ing-1]
                nom = str(row['nombre'])[:w_nom-1]
                sup = str(row['supermercado'])[:w_sup-1]
                pre = f"{row['precio']:.2f}€"
                url = str(row['url'])
                
                # Si la URL es muy larga, la truncamos en la consola para que no salte de línea
                if len(url) > w_url:
                    url_print = url[:w_url-3] + "..."
                else:
                    url_print = url
                    
                linea = f"{ing:<{w_ing}} | {nom:<{w_nom}} | {sup:<{w_sup}} | {pre:<{w_pre}} | {url_print}"
                print(linea)
                
            print("="*120 + "\n")
            # --------------------------------------------------

            # Guardar CSV conjunto (el CSV sí guardará la URL completa y sin truncar)
            df_productos.to_csv(
                "lista_compra_mas_barata_dia.csv",
                index=False,
                encoding="utf-8-sig"
            )
            print("Archivo 'lista_compra_mas_barata_dia.csv' guardado con éxito.")
        else:
            print("\nNo se encontró ningún producto de la lista.")

        return df_productos

    finally:
        driver.quit()


# Pedir múltiples ingredientes separados por comas
entrada_usuario = input("Introduce los ingredientes separados por coma (ej: tomate, cebolla, pollo): ")

# Convertir el texto introducido en una lista de palabras
lista_a_buscar = entrada_usuario.split(",")

# Ejecutar el buscador con la lista entera
df_resultados = buscar_ingredientes(lista_a_buscar)