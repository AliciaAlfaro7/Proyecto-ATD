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

def buscar_ingrediente(ingrediente):

    driver = webdriver.Chrome()
    wait = WebDriverWait(driver, 20)

    productos = []

    try:
        # Abrir DIA
        driver.get("https://www.dia.es/")
        time.sleep(3)

        # Aceptar cookies
        for boton in driver.find_elements(By.TAG_NAME, "button"):
            if "aceptar" in boton.text.lower():
                boton.click()
                time.sleep(2)
                break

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
            raise Exception("No se ha encontrado el buscador de DIA.")

        # Buscar ingrediente
        buscador.clear()
        buscador.send_keys(ingrediente)
        buscador.send_keys(Keys.ENTER)

        wait.until(EC.presence_of_element_located(
            (By.CSS_SELECTOR, "div.search-product-card")
        ))

        time.sleep(2)

        # Patrones para identificar productos y derivados
        derivados = {
            "tomate": [
                r"^tomate\b",
                r"^salsa de tomate\b",
                r"^concentrado de tomate\b"
            ],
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
        tarjetas = driver.find_elements(
            By.CSS_SELECTOR, "div.search-product-card"
        )

        url_mas_barato = None
        precio_minimo = float('inf')

        # 1. EVALUAR PRECIOS EN LA PÁGINA DE BÚSQUEDA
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
            print(f"No se encontraron productos válidos para: {ingrediente}")
            return pd.DataFrame()

        # 2. VISITAR ÚNICAMENTE LA URL DEL PRODUCTO MÁS BARATO
        try:
            driver.get(url_mas_barato)

            wait.until(EC.presence_of_element_located(
                (By.TAG_NAME, "h1")
            ))

            # Extraemos únicamente el nombre oficial del producto
            nombre = driver.find_element(
                By.TAG_NAME, "h1"
            ).text.strip()

            # Guardamos solo las categorías solicitadas
            productos.append({
                "nombre": nombre,
                "supermercado": "DIA",
                "precio": precio_minimo,
                "url": url_mas_barato
            })

        except Exception as e:
            print(f"Error al extraer los detalles del producto: {e}")

        # Crear tabla final
        df_productos = pd.DataFrame(productos)

        # Mostrar resultados en la consola de Spyder
        print("\n--- RESULTADO ---")
        print(df_productos.to_string(index=False))
        print("-----------------\n")

        # Guardar CSV
        nombre_archivo = re.sub(
            r"[^a-zA-Z0-9_-]", "_", ingrediente
        )

        df_productos.to_csv(
            f"producto_mas_barato_dia_{nombre_archivo}.csv",
            index=False,
            encoding="utf-8-sig"
        )

        return df_productos

    finally:
        driver.quit()


# Introducir ingrediente
ingrediente = input("Introduce un ingrediente: ")

df_resultados = buscar_ingrediente(ingrediente)