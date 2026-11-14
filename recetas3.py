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

#Eliminamos espacios, mayusculas y acentos para ayudar a la busqueda
def normalizar_texto(texto: str) -> str:
    texto = texto.strip().lower()
    return "".join(
        c
        for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )

#Acepta las cookies si es necesario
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

#Comprueba si un ingrediente existe en la página (porque sino el num. de recetas = 0)
#Devuelve un bool si esta bien o una lista con recomendaciones si no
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

    # 1. Búsqueda exacta
    coincidencia = next(
        (item for item in catalogo_letra if item["normalizado"] == busqueda_norm),
        None,
    )

    # 2. Fallback singular/plural básico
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





#-------------------------RECETAS-------------------------
def obtener_recetas_de_ingrediente(driver, url_ingrediente: str) -> list:
    """
    Navega a la URL de un ingrediente validado y extrae su lista de recetas.
    """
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






#-------------------------MAIN-------------------------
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

        # Si tenemos un ingrediente válido (directo o elegido de las sugerencias), extraemos recetas
        if url_final:
            recetas = obtener_recetas_de_ingrediente(driver, url_final)
            print(f"\nRecetas con '{nombre_final}' ({len(recetas)} encontradas):")
            for r in recetas:
                print(f"- {r['titulo']}: {r['enlace']}")

    finally:
        driver.quit()