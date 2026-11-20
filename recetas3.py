import os
import re
import unicodedata
from selenium import webdriver
from selenium.common.exceptions import (
    ElementNotInteractableException,
    NoSuchElementException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from buscar_ing_consum import buscar_consum
from buscar_ing_dia import buscar_dia
from buscar_ing_mercadona import buscar_ing_mercadona


# Eliminamos espacios, mayusculas y acentos para ayudar a la busqueda
def normalizar_texto(texto: str) -> str:
    texto = texto.strip().lower()
    return "".join(
        c
        for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )


# Acepta las cookies si es necesario
def aceptar_cookies(driver):
    try:
        boton = WebDriverWait(driver, 4).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "#cookies button[data-ck='aceptar']")
            )
        )
        boton.click()
    except (TimeoutException, NoSuchElementException, ElementNotInteractableException):
        pass












# -------------------------VALIDAR INGREDIENTE-------------------------
# Comprueba si un ingrediente existe en la página (porque sino el num. de recetas = 0)
# Devuelve un bool si esta bien o una lista con recomendaciones si no
def validar_ingrediente(driver, ingrediente_buscado: str) -> dict:
    wait = WebDriverWait(driver, 8)
    respuesta = {
        "valido": False,
        "nombre": ingrediente_buscado,
        "url": None,
        "total_recetas": 0,
        "sugerencias": [],
    }

    busqueda_norm = normalizar_texto(ingrediente_buscado)
    if not busqueda_norm:
        return respuesta

    primera_letra = busqueda_norm[0].upper()
    prefijo = busqueda_norm[:3]

    driver.get("https://www.recetas.com/ingredientes/")
    aceptar_cookies(driver)

    selector_seccion = f"section#l-{primera_letra} ul.lista-ingredientes a"
    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector_seccion)))
    except TimeoutException:
        return respuesta

    enlaces = driver.find_elements(By.CSS_SELECTOR, selector_seccion)
    catalogo_letra = []

    for el in enlaces:
        url_web = el.get_attribute("href")
        try:
            span_num = el.find_element(By.TAG_NAME, "span").text.strip()
            nombre_web = el.text.replace(span_num, "").strip()
            cantidad = int(span_num) if span_num.isdigit() else 0
        except NoSuchElementException:
            nombre_web = el.text.strip()
            cantidad = 0

        if nombre_web and url_web:
            catalogo_letra.append({
                "nombre": nombre_web,
                "normalizado": normalizar_texto(nombre_web),
                "url": url_web,
                "cantidad": cantidad,
            })

    
    coincidencia = next(
        (item for item in catalogo_letra if item["normalizado"] == busqueda_norm),
        None,
    )

    if not coincidencia:
        coincidencia = next(
            (
                item
                for item in catalogo_letra
                if item["normalizado"]
                in (f"{busqueda_norm}s", f"{busqueda_norm}es", busqueda_norm.rstrip("s"))
            ),
            None,
        )

    if coincidencia:
        respuesta["valido"] = True
        respuesta["nombre"] = coincidencia["nombre"]
        respuesta["url"] = coincidencia["url"]
        respuesta["total_recetas"] = coincidencia["cantidad"]
    else:
        respuesta["sugerencias"] = [
            {"nombre": item["nombre"], "cantidad": item["cantidad"], "url": item["url"]}
            for item in catalogo_letra
            if len(prefijo) >= 3 and item["normalizado"].startswith(prefijo)
        ]

    return respuesta
















# -------------------------RECETAS-------------------------
# Explora las recetas con un ingrediente y extrae su lista de recetas.
def obtener_recetas_de_ingrediente(driver, url_ingrediente: str) -> list:
    wait = WebDriverWait(driver, 8)
    recetas = []

    driver.get(url_ingrediente)
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "article.tarjeta")))

    tarjetas = driver.find_elements(By.CSS_SELECTOR, "article.tarjeta")
    for tarjeta in tarjetas:
        titulo = tarjeta.find_element(By.CSS_SELECTOR, ".tarjeta__titulo").text.strip()
        enlace = tarjeta.find_element(
            By.CSS_SELECTOR, "a.tarjeta__enlace"
        ).get_attribute("href")
        recetas.append({"titulo": titulo, "enlace": enlace})

    return recetas

















# ------------------------LISTA DE LA COMPRA-------------------------
EQUIVALENCIAS_SUPER = {
    "huevo": "huevos",
    "yema de huevo": "huevos",
    "clara de huevo": "huevos",
    "media crema": "nata",
    "crema": "nata",
    "queso tipo philadelphia": "queso crema",
    "queso philadelphia": "queso crema",
    "azucar en polvo": "azucar glas",
    "cacao amargo": "cacao puro",
    "extracto de vainilla": "aroma de vainilla",
    "vainilla escencia": "aroma de vainilla",
    "vainilla": "aroma de vainilla",
    "levadura en polvo": "levadura",
    "polvo para hornear": "levadura",
    "hielo cubeteras": "hielo",
    "canela rajita": "canela",
    "azúcar morena":"azúcar moreno",
    "gelatina en polvo":"laminas gelatina",
    "miel blanca": "miel",
}

def limpiar_ingrediente_para_super(raw_nombre: str) -> str:
    texto = raw_nombre.strip().lower()

    # 1. Si hay alternativas con " o " (ej: "Brandy o coñac", "Miel blanca o prepare..."), quedarse con la primera
    if " o " in texto:
        texto = texto.split(" o ")[0].strip()

    # 2. Quitar cantidades o envases colados al inicio (ej: "1 lata de media crema 0 5 crema")
    texto = re.sub(
        r"^\d+([.,]\d+)?\s*(lata|latas|taza|tazas|cucharada|cucharadas|gramos|gr|ml|l|de)\b\s*(de\s+)?",
        "",
        texto,
    )
    # Quitar números sueltos al final (ej: "0 5 crema")
    texto = re.sub(r"\b\d+\s+\d+\s+.*$", "", texto).strip()

    # 3. Quitar coletillas de preparación que confunden al buscador del súper
    coletillas = [
        r"\bpara fre[ií]r\b",
        r"\breducid[oa]s a migajas\b",
        r"\ben polvo\b",
        r"\bpicad[oa]s?\b",
        r"\brallad[oa]s?\b",
        r"\bderretid[oa]s?\b",
        r"\btrocead[oa]s?\b",
        r"\bescencia\b",
        r"\brajita\b",
        r"\bcubeteras\b",
    ]
    for patron in coletillas:
        texto = re.sub(patron, "", texto)

    texto = re.sub(r"\s+", " ", texto).strip()

    # 4. Aplicar equivalencias si coincide tras limpiar tildes
    norm = normalizar_texto(texto)
    if norm in EQUIVALENCIAS_SUPER:
        return EQUIVALENCIAS_SUPER[norm]

    return texto

def generar_lista_compra(ingredientes_receta: list) -> list:

    nombres_buscar = []
    for item in ingredientes_receta:
        if isinstance(item, dict):
            raw = item.get("ingrediente", "").strip()
        else:
            raw = str(item).strip()
        
        nombre = limpiar_ingrediente_para_super(raw)
        if nombre and nombre.lower() not in [n.lower() for n in nombres_buscar]:
            nombres_buscar.append(nombre)

    if not nombres_buscar:
        print("\nNo hay ingredientes válidos para buscar en los supermercados.")
        return []

    print("\nBuscando precios en Consum, DIA y Mercadona...")
    resultados_consum = buscar_consum(nombres_buscar)
    resultados_dia = buscar_dia(nombres_buscar)
    resultados_mercadona = buscar_ing_mercadona(nombres_buscar)

    todos = resultados_consum + resultados_dia + resultados_mercadona

    # Agrupamos opciones por ingrediente y elegimos el más barato
    lista_compra = []
    for nombre in nombres_buscar:
        opciones = [
            prod for prod in todos
            if prod["ingrediente_buscado"].strip().lower() == nombre.lower()
        ]
        if opciones:
            mas_barato = min(opciones, key=lambda x: x["precio"])
            lista_compra.append(mas_barato)
        else:
            lista_compra.append({
                "ingrediente_buscado": nombre,
                "nombre": "No encontrado",
                "supermercado": "-",
                "precio": 0.0,
                "link": ""
            })

    # Imprimimos la lista de la compra final
    print("\n" + "=" * 75)
    print("LISTA DE LA COMPRA MÁS BARATA")
    print("=" * 75)
    total = 0.0
    for item in lista_compra:
        if item["precio"] > 0:
            total += item["precio"]
            print(
                f"- {item['ingrediente_buscado'].capitalize()}: "
                f"{item['nombre']} | {item['supermercado']} | "
                f"{item['precio']:.2f} €\n  Link: {item['link']}"
            )
        else:
            print(f"- {item['ingrediente_buscado'].capitalize()}: No encontrado en ningún súper")

    print("-" * 75)
    print(f"COSTE TOTAL ESTIMADO: {total:.2f} €")
    print("=" * 75)

    return lista_compra













# ------------------------DETALLE RECETA-------------------------
def obtener_detalle_receta(driver, url_receta: str) -> dict:
    wait = WebDriverWait(driver, 8)
    driver.get(url_receta)
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".lista-ing__item")))

    try:
        nombre_receta = driver.find_element(By.TAG_NAME, "h1").text.strip()
    except NoSuchElementException:
        nombre_receta = "Receta sin título"

    elementos_ingredientes = driver.find_elements(By.CSS_SELECTOR, ".lista-ing__item")
    ingredientes = []
    for item in elementos_ingredientes:
        cantidad = item.find_element(By.CSS_SELECTOR, ".cant").text.strip()
        unidad = item.find_element(By.CSS_SELECTOR, ".uni").text.strip()
        nombre = item.find_element(By.CSS_SELECTOR, ".nom").text.strip()
        ingredientes.append({
            "cantidad": cantidad,
            "unidad": unidad,
            "ingrediente": nombre
        })

    elementos_pasos = driver.find_elements(By.CSS_SELECTOR, ".lista-pasos .paso")
    pasos = []
    for paso in elementos_pasos:
        numero = paso.find_element(By.CSS_SELECTOR, ".paso__n").text.strip()
        texto = paso.find_element(By.CSS_SELECTOR, ".paso__txt").text.strip()
        pasos.append(f"Paso {numero}: {texto}")

    return {
        "nombre": nombre_receta,
        "ingredientes": ingredientes,
        "pasos": pasos,
        "url": url_receta
    }
















# -------------------------MAIN-------------------------
if __name__ == "__main__":
    driver = webdriver.Chrome()
    try:
        ingrediente = input("Introduce un ingrediente: ")
        validacion = validar_ingrediente(driver, ingrediente)

        url_final = None
        nombre_final = None

        if validacion["valido"]:
            url_final = validacion["url"]
            nombre_final = validacion["nombre"]
        else:
            print(f"\n'{ingrediente}' no es un ingrediente válido en el índice.")
            if validacion["sugerencias"]:
                print("Ingredientes similares disponibles:")
                for idx, sug in enumerate(validacion["sugerencias"], start=1):
                    print(f"  {idx}. {sug['nombre']} ({sug['cantidad']} recetas)")

                opcion = input("\nElige un número para ver sus recetas (o Enter para salir): ").strip()
                if opcion.isdigit() and 1 <= int(opcion) <= len(validacion["sugerencias"]):
                    elegido = validacion["sugerencias"][int(opcion) - 1]
                    url_final = elegido["url"]
                    nombre_final = elegido["nombre"]
            else:
                print("No se encontraron sugerencias que compartan las 3 primeras letras.")

        # Si tenemos un ingrediente válido, extraemos y listamos sus recetas numeradas
        if url_final:
            recetas = obtener_recetas_de_ingrediente(driver, url_final)
            print(f"\nRecetas con '{nombre_final}' ({len(recetas)} encontradas):")
            for idx, r in enumerate(recetas, start=1):
                print(f"  {idx}. {r['titulo']}")

            # Selección de receta por índice
            if recetas:
                sel = input("\nIntroduce el número de la receta que quieres ver (o Enter para salir): ").strip()
                if sel.isdigit() and 1 <= int(sel) <= len(recetas):
                    receta_elegida = recetas[int(sel) - 1]
                    detalle = obtener_detalle_receta(driver, receta_elegida["enlace"])
                    
                    print("=" * 60)
                    print(detalle["nombre"].upper())
                    print("=" * 60)

                    print("\n--- INGREDIENTES ---")
                    for ing in detalle["ingredientes"]:
                        partes = [ing["cantidad"], ing["unidad"], ing["ingrediente"]]
                        texto_ing = " ".join(p for p in partes if p)
                        print(f"  - {texto_ing}")

                    print("\n--- PASOS ---")
                    for paso in detalle["pasos"]:
                        print(f"  {paso}\n")

                    generar_lista_compra(detalle["ingredientes"])
                elif sel:
                    print("Número de receta no válido.")

    finally:
        driver.quit()