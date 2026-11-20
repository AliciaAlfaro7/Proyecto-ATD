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
                    print(f"\nBuscando en DIA: {consulta}...")
                else:
                    print(f"  -> Reintentando en DIA con la primera palabra: '{consulta}'...")

                # Localizar buscador (si no está visible, recargamos la home)
                buscador = None
                for intento_buscador in range(2):
                    for campo in driver.find_elements(By.TAG_NAME, "input"):
                        if not campo.is_displayed():
                            continue
                        atributos = (
                            (campo.get_attribute("placeholder") or "") + " " +
                            (campo.get_attribute("aria-label") or "") + " " +
                            (campo.get_attribute("name") or "")
                        ).lower()

                        if "buscar" in atributos or "search" in atributos:
                            buscador = campo
                            break
                    if buscador:
                        break
                    driver.get("https://www.dia.es/")
                    time.sleep(2)

                if buscador is None:
                    print(f"Error: No se encontró el buscador para {consulta}")
                    break

                # Limpiar buscador de forma segura y lanzar búsqueda
                buscador.click()
                buscador.send_keys(Keys.CONTROL, "a")
                buscador.send_keys(Keys.BACKSPACE)
                buscador.send_keys(consulta)
                buscador.send_keys(Keys.ENTER)

                # Esperar a que carguen las tarjetas de resultados
                try:
                    wait.until(EC.presence_of_element_located(
                        (By.CSS_SELECTOR, "div.search-product-card")
                    ))
                    time.sleep(1.5)
                except TimeoutException:
                    print(f"  -> No se encontraron resultados para: {consulta}.")
                    continue

                # Patrones para identificar productos y derivados
                derivados = {
                    "tomate": [r"^tomate(s)?\b", r"^salsa de tomate\b", r"^concentrado de tomate\b"],
                    "patata": [r"^patata(s)?\b"],
                    "papa": [r"^papa(s)?\b"],
                    "arroz": [r"^arroz\b"],
                    "cebolla": [r"^cebolla(s)?\b"],
                    "pollo": [r"^pollo\b"],
                    "pimiento": [r"^pimiento(s)?\b"],
                    "vainilla": [r"^vainilla\b", r"^aroma de vainilla\b", r"^esencia de vainilla\b"],
                    "canela": [r"^canela\b"],
                }

                patrones = derivados.get(
                    consulta.lower(),
                    [r"^" + re.escape(consulta.lower()) + r"(s|es)?\b"]
                )
                patron = re.compile("|".join(patrones), re.I)

                # Obtener tarjetas de resultados
                tarjetas = driver.find_elements(By.CSS_SELECTOR, "div.search-product-card")

                url_mas_barato = None
                precio_minimo = float('inf')

                for tarjeta in tarjetas:
                    texto_tarjeta = tarjeta.text
                    lineas = texto_tarjeta.split("\n")

                    if not lineas:
                        continue

                    nombre_tarjeta = lineas[0].strip()

                    # Evitar falsos amigos si buscamos huevos (ej. huevos de chocolate)
                    if consulta.lower() in ("huevo", "huevos") and any(
                        w in nombre_tarjeta.lower() for w in ("chocolate", "sorpresa", "kinder", "hilado")
                    ):
                        continue

                    if patron.search(nombre_tarjeta):
                        precios_match = re.findall(r"(\d+[,.]\d{2})\s*€", texto_tarjeta)

                        if precios_match:
                            precio_actual = float(precios_match[0].replace(",", "."))

                            if 0 < precio_actual < precio_minimo:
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
                    print(f"  -> No hubo coincidencias exactas válidas para: {consulta}")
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
                    print(f"  -> ¡Añadido! {nombre} por {precio_minimo:.2f} €")
                except Exception as e:
                    print(f"  -> Error al extraer detalles de {consulta}: {e}")

                break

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