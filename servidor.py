#Server1, funcionalidad basica
#Hay que añadir:
#Añadir eliminar ingrediente al menu.
#Pasar todos los ingredientes a minusculas.
#Limpiar la pantalla cada vez que sale el menu
#...
#Se pide al iniciar un ingrediente principal, y se abre el menu.
#Si no encuentra el ingrediente dice que no es válido y muestra algunos 
#parecidos o pide otro.
#Menu inicial:
    #1. Explorar recetas
    #2. Cambiar ingrediente principal
    #3. Buscar ingrediente en supermercados
    #4. Salir
#Despues, el 1 bucara las recetas en la página, metodo en recetas3.py
#mostrará una lista de recetas numeradas. Excepto si escribes VOLVER volverá al menu principal.
#Poner un print para que sepan que pueden VOLVER.
#Al pulsar el numero correspondiente o volvera o abrira la receta.
#Si abre una receta, mostrara el nombre, la lista de ingredientes y los pasos 
#de la elaboración. Además de un mini menu, con las opciones Volver, buscar todos los ingredientes, 
#descargar recete o salir.
#Si se pulsa salir se desconecta el cliente, ha logrado su objetivo.
#Si pulsa volver, vuelve pero a la lista de recetas no al menu.
#Si es descargar la receta crear un archivo con la info de la receta.
#Si le da a buscar ingredientes, mediante el metodo en recetas3 buscar en los supers
#y devolvera la lista de la compra. y pregunta si volver a la receta, al menu o salir
#Descargar en cualquier momento no altera lo que se muestra por pantalla salvo
#añadir una linea de Archivo descargado. 
import re
from socket import *
from selenium import webdriver
from selenium.common.exceptions import ElementClickInterceptedException
from selenium.webdriver.remote.webelement import WebElement
import recetas3
from recetas3 import (
    validar_ingrediente,
    obtener_recetas_de_ingrediente,
    obtener_detalle_receta,
    generar_lista_compra,
)

HOST = ""
PORT = 12000
LIMPIAR = "\033[2J\033[H"

# 1. Evita que un elemento superpuesto (como el buscador de DIA) rompa el .click()
_original_click = WebElement.click


def _click_seguro(self):
    try:
        _original_click(self)
    except ElementClickInterceptedException:
        self._parent.execute_script("arguments[0].focus(); arguments[0].click();", self)


WebElement.click = _click_seguro


# 2. Protege cada scraper en recetas3 para que un fallo en un súper no tire el servidor
def _envolver_scraper(func, nombre_super: str):
    def _wrapper(ingredientes):
        try:
            return func(ingredientes)
        except Exception as e:
            print(f"[Aviso] Error al buscar en {nombre_super}: {e}")
            return []

    return _wrapper


recetas3.buscar_consum = _envolver_scraper(recetas3.buscar_consum, "Consum")
recetas3.buscar_dia = _envolver_scraper(recetas3.buscar_dia, "DIA")
recetas3.buscar_ing_mercadona = _envolver_scraper(
    recetas3.buscar_ing_mercadona, "Mercadona"
)


def limpiar_nombre_archivo(texto: str) -> str:
    limpio = re.sub(r'[\\/*?:"<>|]', "", texto.strip().lower())
    limpio = re.sub(r"\s+", "_", limpio)
    return limpio[:50] or "descarga"


def formatear_receta(detalle: dict) -> str:
    lineas = [
        "=" * 60,
        detalle["nombre"].upper(),
        "=" * 60,
        "\n--- INGREDIENTES ---",
    ]
    for ing in detalle["ingredientes"]:
        partes = [ing["cantidad"], ing["unidad"], ing["ingrediente"]]
        texto_ing = " ".join(p for p in partes if p)
        lineas.append(f"  - {texto_ing}")

    lineas.append("\n--- PASOS ---")
    for paso in detalle["pasos"]:
        lineas.append(f"  {paso}\n")

    return "\n".join(lineas)


def formatear_lista_compra(lista_compra: list) -> str:
    lineas = [
        "=" * 70,
        "LISTA DE LA COMPRA MÁS BARATA",
        "=" * 70,
    ]
    total = 0.0
    for item in lista_compra:
        if item["precio"] > 0:
            total += item["precio"]
            lineas.append(
                f"- {item['ingrediente_buscado'].capitalize()}: "
                f"{item['nombre']} | {item['supermercado']} | {item['precio']:.2f} €\n"
                f"  Link: {item['link']}"
            )
        else:
            lineas.append(
                f"- {item['ingrediente_buscado'].capitalize()}: No encontrado en ningún súper"
            )

    lineas.append("-" * 70)
    lineas.append(f"COSTE TOTAL ESTIMADO: {total:.2f} €")
    lineas.append("=" * 70)
    return "\n".join(lineas)


def guardar_archivo_receta(detalle: dict) -> str:
    nombre_archivo = f"receta_{limpiar_nombre_archivo(detalle['nombre'])}.txt"
    contenido = formatear_receta(detalle) + f"\nEnlace original: {detalle['url']}\n"
    with open(nombre_archivo, "w", encoding="utf-8") as f:
        f.write(contenido)
    return nombre_archivo


def guardar_archivo_lista(lista_compra: list, etiqueta: str = "supermercados") -> str:
    nombre_archivo = f"lista_compra_{limpiar_nombre_archivo(etiqueta)}.txt"
    contenido = formatear_lista_compra(lista_compra) + "\n"
    with open(nombre_archivo, "w", encoding="utf-8") as f:
        f.write(contenido)
    return nombre_archivo


def pedir_ingrediente_valido(
    connectionSocket, driver, prompt_inicial: str, permitir_volver: bool = False
):
    mensaje_actual = prompt_inicial
    sugerencias_actuales = []

    while True:
        connectionSocket.send(mensaje_actual.encode())
        entrada = connectionSocket.recv(1024).decode().strip().lower()
        if not entrada:
            return None

        if permitir_volver and entrada == "volver":
            return "VOLVER"

        if (
            sugerencias_actuales
            and entrada.isdigit()
            and 1 <= int(entrada) <= len(sugerencias_actuales)
        ):
            elegido = sugerencias_actuales[int(entrada) - 1]
            return elegido["nombre"].lower(), elegido["url"]

        validacion = validar_ingrediente(driver, entrada)
        if validacion["valido"]:
            return validacion["nombre"].lower(), validacion["url"]

        sugerencias_actuales = validacion["sugerencias"]
        if sugerencias_actuales:
            listado_sug = "\n".join(
                f"  {idx}. {sug['nombre'].lower()} ({sug['cantidad']} recetas)"
                for idx, sug in enumerate(sugerencias_actuales, start=1)
            )
            extra_volver = " o escribe VOLVER para cancelar" if permitir_volver else ""
            mensaje_actual = (
                f"{LIMPIAR}[!] '{entrada}' no es un ingrediente válido.\n"
                f"Ingredientes parecidos disponibles:\n{listado_sug}\n\n"
                f"Elige un número de la lista, escribe otro ingrediente{extra_volver}:"
            )
        else:
            extra_volver = " (o escribe VOLVER para cancelar)" if permitir_volver else ""
            mensaje_actual = (
                f"{LIMPIAR}[!] '{entrada}' no es válido y no se encontraron ingredientes parecidos.\n"
                f"Introduce otro ingrediente{extra_volver}:"
            )


def gestionar_lista_compra(connectionSocket, lista_compra: list, etiqueta: str) -> str:
    aviso_descarga = ""

    while True:
        pantalla = (
            f"{LIMPIAR}{formatear_lista_compra(lista_compra)}"
            f"{aviso_descarga}\n\n"
            "--- OPCIONES LISTA DE LA COMPRA ---\n"
            "1. Volver a la receta\n"
            "2. Volver al menú principal\n"
            "3. Descargar lista de la compra\n"
            "4. Salir\n"
            "Elige una opción (1-4):"
        )
        connectionSocket.send(pantalla.encode())
        opcion = connectionSocket.recv(1024).decode().strip()

        if not opcion or opcion == "4":
            connectionSocket.send("SALIR".encode())
            return "SALIR"
        elif opcion == "1":
            return "RECETA"
        elif opcion == "2":
            return "MENU"
        elif opcion == "3":
            archivo = guardar_archivo_lista(lista_compra, etiqueta)
            aviso_descarga = f"\n[OK] Archivo descargado: {archivo}"
        else:
            aviso_descarga = "\n[Error] Opción no válida. Elige un número del 1 al 4."


def gestionar_detalle_receta(connectionSocket, detalle: dict) -> str:
    aviso_descarga = ""

    while True:
        pantalla = (
            f"{LIMPIAR}{formatear_receta(detalle)}"
            f"{aviso_descarga}\n"
            "--- OPCIONES DE RECETA ---\n"
            "1. Volver a la lista de recetas\n"
            "2. Buscar todos los ingredientes en supermercados\n"
            "3. Descargar receta\n"
            "4. Salir\n"
            "Elige una opción (1-4):"
        )
        connectionSocket.send(pantalla.encode())
        opcion = connectionSocket.recv(1024).decode().strip()

        if not opcion or opcion == "4":
            connectionSocket.send("SALIR".encode())
            return "SALIR"
        elif opcion == "1":
            return "LISTA_RECETAS"
        elif opcion == "2":
            connectionSocket.send(
                f"INFO:{LIMPIAR}Buscando ingredientes...\n".encode()
            )
            try:
                lista_compra = generar_lista_compra(detalle["ingredientes"])
            except Exception as e:
                aviso_descarga = f"\n[Error] No se pudo completar la búsqueda en supermercados ({e})."
                continue

            destino = gestionar_lista_compra(
                connectionSocket, lista_compra, detalle["nombre"]
            )
            if destino in ("MENU", "SALIR"):
                return destino
        elif opcion == "3":
            archivo = guardar_archivo_receta(detalle)
            aviso_descarga = f"\n[OK] Archivo descargado: {archivo}"
        else:
            aviso_descarga = "\n[Error] Opción no válida. Elige un número del 1 al 4."


def explorar_recetas_cliente(connectionSocket, driver, principal: str, url_principal: str) -> str:
    try:
        recetas = obtener_recetas_de_ingrediente(driver, url_principal)
    except Exception as e:
        return f"ERROR:No se pudieron cargar las recetas ({e})"

    if not recetas:
        return f"ERROR:No se encontraron recetas para '{principal}'."

    aviso = ""
    while True:
        listado = "\n".join(
            f"  {idx}. {r['titulo']}" for idx, r in enumerate(recetas, start=1)
        )
        pantalla = (
            f"{LIMPIAR}--- RECETAS CON '{principal.upper()}' ({len(recetas)} encontradas) ---\n"
            f"{listado}\n"
            f"{aviso}\n"
            f"Introduce el número de la receta (1-{len(recetas)}) o escribe VOLVER para regresar al menú principal:"
        )
        connectionSocket.send(pantalla.encode())
        seleccion = connectionSocket.recv(1024).decode().strip().lower()

        if not seleccion:
            return "SALIR"
        if seleccion == "volver":
            return "MENU"

        if seleccion.isdigit() and 1 <= int(seleccion) <= len(recetas):
            receta_elegida = recetas[int(seleccion) - 1]
            try:
                detalle = obtener_detalle_receta(driver, receta_elegida["enlace"])
            except Exception as e:
                aviso = f"\n[Error] No se pudo abrir esa receta ({e}). Prueba con otra.\n"
                continue

            resultado = gestionar_detalle_receta(connectionSocket, detalle)
            if resultado in ("MENU", "SALIR"):
                return resultado
            aviso = ""
        else:
            aviso = f"\n[Error] Opción no válida. Escribe un número del 1 al {len(recetas)} o VOLVER.\n"


def buscar_supermercados_menu(connectionSocket) -> str:
    prompt = (
        f"{LIMPIAR}--- BUSCAR INGREDIENTES EN SUPERMERCADOS ---\n"
        "Introduce el ingrediente (o varios separados por comas) en minúsculas,\n"
        "o escribe VOLVER para regresar al menú principal:"
    )
    connectionSocket.send(prompt.encode())
    entrada = connectionSocket.recv(1024).decode().strip().lower()

    if not entrada:
        return "SALIR"
    if entrada == "volver":
        return "MENU"

    ingredientes = [ing.strip() for ing in entrada.split(",") if ing.strip()]
    if not ingredientes:
        return "MENU"

    connectionSocket.send(
        f"INFO:{LIMPIAR}Buscando ingredientes...\n".encode()
    )
    try:
        lista_compra = generar_lista_compra(ingredientes)
    except Exception as e:
        print(f"[Error] Fallo general buscando ingredientes: {e}")
        return "MENU"

    aviso_descarga = ""

    while True:
        pantalla = (
            f"{LIMPIAR}{formatear_lista_compra(lista_compra)}"
            f"{aviso_descarga}\n\n"
            "--- OPCIONES ---\n"
            "1. Volver al menú principal\n"
            "2. Descargar lista de la compra\n"
            "3. Salir\n"
            "Elige una opción (1-3):"
        )
        connectionSocket.send(pantalla.encode())
        opcion = connectionSocket.recv(1024).decode().strip()

        if not opcion or opcion == "3":
            connectionSocket.send("SALIR".encode())
            return "SALIR"
        elif opcion == "1":
            return "MENU"
        elif opcion == "2":
            archivo = guardar_archivo_lista(lista_compra, "_".join(ingredientes))
            aviso_descarga = f"\n[OK] Archivo descargado: {archivo}"
        else:
            aviso_descarga = "\n[Error] Opción no válida. Elige un número del 1 al 3."


def manejar_cliente(connectionSocket):
    driver = webdriver.Chrome()
    try:
        resultado_inicio = pedir_ingrediente_valido(
            connectionSocket,
            driver,
            "Conectado. Introduce el ingrediente principal:",
            permitir_volver=False,
        )
        if not resultado_inicio:
            return

        principal, url_principal = resultado_inicio
        mensaje_estado = f"[OK] Ingrediente principal seleccionado: '{principal}'."

        while True:
            menu_principal = (
                f"{LIMPIAR}{mensaje_estado}\n\n"
                f"--- MENÚ PRINCIPAL (Ingrediente: {principal}) ---\n"
                "1. Explorar recetas\n"
                "2. Cambiar ingrediente principal\n"
                "3. Buscar ingrediente en supermercados\n"
                "4. Salir\n"
                "Elige una opción (1-4):"
            )
            connectionSocket.send(menu_principal.encode())

            opcion = connectionSocket.recv(1024).decode().strip()
            if not opcion:
                break

            if opcion == "1":
                res = explorar_recetas_cliente(
                    connectionSocket, driver, principal, url_principal
                )
                if res == "SALIR":
                    break
                elif res.startswith("ERROR:"):
                    mensaje_estado = f"[!] {res.split(':', 1)[1]}"
                else:
                    mensaje_estado = f"Ingrediente principal activo: '{principal}'."

            elif opcion == "2":
                nuevo = pedir_ingrediente_valido(
                    connectionSocket,
                    driver,
                    f"{LIMPIAR}Introduce el nuevo ingrediente principal (o escribe VOLVER para cancelar):",
                    permitir_volver=True,
                )
                if not nuevo:
                    break
                if nuevo == "VOLVER":
                    mensaje_estado = "Cambio de ingrediente cancelado."
                else:
                    principal, url_principal = nuevo
                    mensaje_estado = f"[OK] Ingrediente principal cambiado a '{principal}'."

            elif opcion == "3":
                res = buscar_supermercados_menu(connectionSocket)
                if res == "SALIR":
                    break
                mensaje_estado = f"Ingrediente principal activo: '{principal}'."

            elif opcion == "4":
                connectionSocket.send("SALIR".encode())
                break

            else:
                mensaje_estado = "[Error] Opción no válida. Elige un número del 1 al 4."

    finally:
        driver.quit()


def iniciar_servidor():
    serverSocket = socket(AF_INET, SOCK_STREAM)
    serverSocket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
    serverSocket.bind((HOST, PORT))
    serverSocket.listen(1)
    print(f"Servidor listo y escuchando en el puerto {PORT}...")

    try:
        while True:
            connectionSocket, addr = serverSocket.accept()
            print(f"Cliente conectado desde {addr}")
            try:
                manejar_cliente(connectionSocket)
            except Exception as e:
                print(f"[Error inesperado con {addr}]: {e}")
            finally:
                connectionSocket.close()
                print(f"Conexión cerrada con {addr}\n")
    except KeyboardInterrupt:
        print("\nApagando servidor...")
    finally:
        serverSocket.close()


if __name__ == "__main__":
    iniciar_servidor()