#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 13 16:02:01 2026

@author: Alicia
"""

# CÓDIGO PARA EXTRAER DATOS DE CONSUM


# %pip install selenium

import re
import pandas as pd
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
import time
from bs4 import BeautifulSoup

from selenium.webdriver.chrome.options import Options 


driver = webdriver.Chrome() 
driver.get("https://www.consum.es") 

driver.implicitly_wait(10) 
# time.sleep(5) 
# driver.quit()


# Aceptar cookies

try: 
    boton_aceptar = driver.find_element(by=By.ID, value='onetrust-accept-btn-handler')
    print('Cookies aceptadas')
except:
    print('No he encontrado el botón')

boton_aceptar.click()


#  --> Pulsar "Haz tu pedido"

botones_pedido = driver.find_elements(
    by=By.CSS_SELECTOR,
    value="a.boton3[href*='tienda.consum.es']"
)

for boton_pedido in botones_pedido:
    if boton_pedido.is_displayed():
        pestanas_antes = driver.window_handles
        print(boton_pedido.text)
        boton_pedido.click()
        time.sleep(5)

        if len(driver.window_handles) > len(pestanas_antes):
            driver.switch_to.window(driver.window_handles[-1])

        print(driver.current_url)
        break
else:
    print("No encuentro el enlace visible. URL actual:", driver.current_url)


# EJERCICIO --> Descargar el catálogo por páginas y mostrar nombre y precio

url = "https://tienda.consum.es/api/rest/V1.0/catalog/product"

productos_por_id = {}
offset = 0
limite = 20
total = None

while total is None or offset < total:
    # En la última petición pedimos solo los productos que faltan.
    limite_actual = limite if total is None else min(limite, total - offset)

    respuesta = requests.get(
        url,
        params={
            "showRecommendations": "false",
            "offset": offset,
            "limit": limite_actual
        },
        timeout=30
    )
    respuesta.raise_for_status()

    datos = respuesta.json()
    pagina = datos.get("products", [])
    total = datos.get("totalCount", 0)

    if not pagina:
        print("La respuesta no contiene más productos en el offset", offset)
        break

    # Conserva una sola fila por producto, usando su ID como clave.
    for producto in pagina:
        identificador = producto.get("id")
        if identificador is None:
            identificador = producto.get("ean") or producto.get("code")
        if identificador is not None:
            productos_por_id[str(identificador)] = producto

    offset += len(pagina)
    # print("Offset:", offset, "| productos únicos:", len(productos_por_id), "| total anunciado:", total)

productos = list(productos_por_id.values())

# Dejamos únicamente nombre, marca y precio para la tabla y el CSV.
filas = []
for producto in productos:
    datos_producto = producto.get("productData", {})

    marca_datos = datos_producto.get("brand", {})
    if isinstance(marca_datos, dict):
        marca = marca_datos.get("name", "")
    else:
        marca = marca_datos or ""

    precios = producto.get("priceData", {}).get("prices", [])
    precio = None
    for dato_precio in precios:
        if dato_precio.get("id") == "PRICE":
            precio = dato_precio.get("value", {}).get("centAmount")
            break
    if precio is None and precios:
        precio = precios[0].get("value", {}).get("centAmount")

    filas.append({
        "Nombre": datos_producto.get("name", ""),
        "Marca": marca,
        "Precio (€)": precio})

tabla = pd.DataFrame(filas, columns=["Nombre", "Marca", "Precio (€)"])
# display(tabla)

tabla.to_csv("productos_consum.csv", index=False, encoding="utf-8-sig")
import os
print("CSV guardado en:", os.path.abspath("productos_consum.csv"))
print("Productos únicos guardados:", len(tabla))


 

