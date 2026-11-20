# BUSCAR PRODUCTOS CONSUM POR INGREDINETES

import json
import re
import unicodedata
from urllib.parse import urlencode, quote

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException


def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", texto).split()


def buscar_consum(ingredientes):
    if isinstance(ingredientes, str):
        ingredientes = ingredientes.split(",")

    driver = webdriver.Chrome()
    driver.maximize_window()
    espera = WebDriverWait(driver, 15)
    api = "https://tienda.consum.es/api/rest/V1.0/catalog/product"
    resultados = []

    try:
        driver.get("https://tienda.consum.es/es")

        # Aceptar cookies si aparece el aviso.
        try:
            espera.until(lambda d: d.execute_script("""
                const boton = document.getElementById(
                    "onetrust-accept-btn-handler"
                );
                if (boton && boton.offsetParent !== null) {
                    boton.click();
                    return true;
                }
                return false;
            """))
        except TimeoutException:
            pass

        for ingrediente in ingredientes:
            ingrediente = ingrediente.strip()
            if not ingrediente:
                continue

            # Preparar intentos: primero el texto completo y, si tiene espacios, solo la primera palabra
            intentos = [ingrediente]
            if " " in ingrediente:
                primera_palabra = ingrediente.split(" ", 1)[0].strip()
                if primera_palabra and primera_palabra.lower() != ingrediente.lower():
                    intentos.append(primera_palabra)

            for idx, consulta in enumerate(intentos):
                if idx == 0:
                    print(f"\nBuscando en Consum: {consulta}...")
                else:
                    print(f"  -> Reintentando en Consum con la primera palabra: '{consulta}'...")

                # Intentar escribir en el buscador si está visible (opcional para la API)
                try:
                    buscador = WebDriverWait(driver, 5).until(lambda d: next(
                        (
                            campo for campo in d.find_elements(By.TAG_NAME, "input")
                            if campo.is_displayed()
                            and "buscar" in (
                                (campo.get_attribute("placeholder") or "")
                                + " "
                                + (campo.get_attribute("aria-label") or "")
                            ).lower()
                        ),
                        False
                    ))
                    buscador.clear()
                    buscador.send_keys(consulta, Keys.ENTER)
                except Exception:
                    pass

                # Descargar todas las páginas de resultados de ese término.
                productos = []
                offset = 0
                limite = 50

                while True:
                    parametros = urlencode({
                        "q": consulta,
                        "showRecommendations": "false",
                        "offset": offset,
                        "limit": limite
                    })

                    texto = driver.execute_async_script("""
                        const callback = arguments[arguments.length - 1];
                        fetch(arguments[0])
                            .then(respuesta => respuesta.text())
                            .then(callback)
                            .catch(() => callback(""));
                    """, f"{api}?{parametros}")

                    try:
                        datos = json.loads(texto)
                    except (json.JSONDecodeError, TypeError):
                        print(f"  -> No pude leer los resultados para: {consulta}")
                        break

                    pagina = datos.get("products", [])
                    if not pagina:
                        break

                    productos.extend(pagina)
                    offset += len(pagina)

                    total = datos.get("totalCount")
                    if total is not None and offset >= total:
                        break
                    if len(pagina) < limite:
                        break

                terminos = normalizar(consulta)
                if not terminos:
                    continue

                opciones = []

                for producto in productos:
                    info = producto.get("productData", {})
                    nombre = info.get("name", "Sin nombre")
                    palabras = normalizar(nombre)

                    # Exige que el producto empiece por el término buscado.
                    if len(palabras) < len(terminos):
                        continue
                    if any(
                        palabra.rstrip("s") != termino.rstrip("s")
                        for palabra, termino in zip(palabras, terminos)
                    ):
                        continue

                    # Evitar errores con huevo
                    if terminos[0].rstrip("s") == "huevo" and any(
                        w in palabras for w in ("chocolate", "sorpresa", "kinder", "hilado", "pascua")
                    ):
                        continue

                    precios = producto.get("priceData", {}).get("prices", [])
                    dato_precio = next(
                        (p for p in precios if p.get("id") == "PRICE"),
                        None
                    )
                    if not dato_precio:
                        continue

                    try:
                        # Consum devuelve este valor en euros.
                        precio = float(
                            dato_precio.get("value", {}).get("centAmount")
                        )
                    except (TypeError, ValueError):
                        continue

                    if precio <= 0:
                        continue

                    # Construir el enlace directamente con los datos de la API.
                    slug = producto.get("slug") or info.get("slug")
                    codigo = (
                        producto.get("code")
                        or info.get("code")
                        or producto.get("id")
                    )
                    if not slug:
                        slug = "-".join(palabras)

                    if codigo:
                        enlace = (
                            "https://tienda.consum.es/es/p/"
                            f"{quote(slug)}/{quote(str(codigo))}"
                        )
                    else:
                        enlace = "Enlace directo no disponible"

                    opciones.append({
                        "ingrediente_buscado": ingrediente,
                        "nombre": nombre,
                        "supermercado": "Consum",
                        "precio": precio,
                        "link": enlace
                    })

                if opciones:
                    barato = min(opciones, key=lambda producto: producto["precio"])
                    resultados.append(barato)
                    print(f"  -> ¡Añadido! {barato['nombre']} por {barato['precio']:.2f} €")
                    break
                else:
                    print(f"  -> No hubo coincidencias válidas para: {consulta}")

    finally:
        driver.quit()

    return resultados


if __name__ == "__main__":
    ingredientes = input("Ingredientes separados por comas: ")
    resultados = buscar_consum(ingredientes)