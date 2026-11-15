# -*- coding: utf-8 -*-
"""
Created on Fri Nov 13 16:24:46 2026

@author: somos
"""

# %pip install selenium pandas

import pandas as pd
import re
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Abrir DIA
driver = webdriver.Chrome()
wait = WebDriverWait(driver, 20)

try:
    driver.get("https://www.dia.es/")
    time.sleep(3)

    # Aceptar cookies
    for boton in driver.find_elements(By.TAG_NAME, "button"):
        if "aceptar" in boton.text.lower():
            boton.click()
            time.sleep(2)
            break

    # Acceder a una categoría
    url_categoria = "https://www.dia.es/verano/listo-para-comer/c/L2332"
    driver.get(url_categoria)

    wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, "div.search-product-card")
    ))

    # Obtener enlaces de los productos
    tarjetas = driver.find_elements(
        By.CSS_SELECTOR, "div.search-product-card"
    )

    enlaces = list(dict.fromkeys(
        tarjeta.find_element(
            By.CSS_SELECTOR, "a.search-product-card__product-link"
        ).get_attribute("href")
        for tarjeta in tarjetas
    ))

    # Extraer información de cada producto
    productos = []

    for url in enlaces:
        try:
            driver.get(url)

            wait.until(EC.presence_of_element_located(
                (By.TAG_NAME, "h1")
            ))

            nombre = driver.find_element(
                By.TAG_NAME, "h1"
            ).text.strip()

            texto = driver.find_element(
                By.TAG_NAME, "body"
            ).text

            # Extraer el precio real
            precio_match = re.search(
                r"(\d+[,.]\d{2})\s*€\s*\(",
                texto
            )

            # Extraer el precio por kilo
            kilo_match = re.search(
                r"\((\d+[,.]\d{2})\s*€/KILO\)",
                texto,
                re.I
            )

            # Extraer la unidad
            unidad_match = re.search(
                r"(\d+(?:[,.]\d+)?)\s*(kg|g|l|ml)\b",
                nombre,
                re.I
            )

            productos.append({
                "nombre_producto": nombre,
                "supermercado": "DIA",
                "precio": (
                    float(precio_match.group(1).replace(",", "."))
                    if precio_match else None
                ),
                "precio_por_kg": (
                    float(kilo_match.group(1).replace(",", "."))
                    if kilo_match else None
                ),
                "unidad": (
                    unidad_match.group(0)
                    if unidad_match else None
                ),
                "categoria": None,
                "fecha_extraccion": datetime.now().strftime("%Y-%m-%d"),
                "url_producto": url
            })

        except Exception:
            continue

    # Crear tabla final
    df_productos = pd.DataFrame(productos).drop_duplicates(
        subset=["nombre_producto"]
    ).reset_index(drop=True)

    # Mostrar únicamente la tabla
    # display(df_productos)

    # Guardar resultados
    df_productos.to_csv(
        "productos_dia.csv",
        index=False,
        encoding="utf-8-sig"
    )

finally:
    driver.quit()

