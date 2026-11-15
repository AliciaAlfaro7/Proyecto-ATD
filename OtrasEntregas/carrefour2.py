#ERROR 403 FORBIDDEN, CARREFOUR PROHIBE EL REQUEST
import requests
from bs4 import BeautifulSoup


def extraer_productos_carrefour(url):
    # Cabeceras para simular una petición de un navegador real
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            " (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
        )
    }

    # Realizamos la petición GET
    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        print(f"Error al acceder a la página: Status {response.status_code} {response.reason}")
        return

    # Parseamos el contenido HTML
    soup = BeautifulSoup(response.content, "html.parser")

    # Lista para almacenar los resultados
    productos = []

    # Buscamos los contenedores de los productos (las clases pueden cambiar según la web)
    tarjetas_producto = soup.find_all(
        "div", class_="product-card"
    )  # Ajustar clase según la estructura actual

    for tarjeta in tarjetas_producto:
        # Extraer el nombre del producto
        nombre_elem = tarjeta.find(
            "a", class_="product-card__title"
        )  # Ajustar etiqueta/clase
        nombre = (
            nombre_elem.get_text(strip=True)
            if nombre_elem
            else "Nombre no encontrado"
        )

        # Extraer el precio
        precio_elem = tarjeta.find(
            "span", class_="product-card__price"
        )  # Ajustar etiqueta/clase
        precio = (
            precio_elem.get_text(strip=True)
            if precio_elem
            else "Precio no encontrado"
        )

        productos.append({"producto": nombre, "precio": precio})

    # Mostrar la lista por pantalla
    print(f"\n--- LISTA DE PRODUCTOS ({len(productos)}) ---")
    for prod in productos:
        print(f"• {prod['producto']} -> {prod['precio']}")


if __name__ == "__main__":
    # URL de la categoría (ejemplo: Frescos en Carrefour)
    url_target = "https://www.carrefour.es/supermercado/el-mercado/cat20002/c"
    extraer_productos_carrefour(url_target)