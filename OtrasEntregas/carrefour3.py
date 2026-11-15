from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright


def extraer_productos_carrefour(url):
    with sync_playwright() as p:
        # Lanzamos el navegador (puedes cambiar headless=True si no quieres ver la ventana)
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                " (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
        )
        page = context.new_page()

        print("Cargando la página de Carrefour...")
        page.goto(url, wait_until="domcontentloaded", timeout=60000)

        # Aceptar cookies si aparece el botón para evitar que bloquee la vista
        try:
            page.wait_for_selector("#onetrust-accept-btn-handler", timeout=5000)
            page.click("#onetrust-accept-btn-handler")
        except Exception:
            pass

        # Esperamos a que cargue la rejilla de productos
        page.wait_for_timeout(3000)

        # Obtenemos el HTML renderizado completo
        html = page.content()
        browser.close()

    # Parseamos el HTML con BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    productos = []

    # Selectores actuales de las tarjetas de producto en Carrefour
    tarjetas_producto = soup.select(
        ".product-card, .product-card-item, article"
    )

    for tarjeta in tarjetas_producto:
        # Intentar extraer el título
        nombre_elem = tarjeta.select_one(
            ".product-card__title, .product-card__title-link, h2, h3"
        )
        nombre = (
            nombre_elem.get_text(strip=True)
            if nombre_elem
            else "Nombre no encontrado"
        )

        # Intentar extraer el precio
        precio_elem = tarjeta.select_one(
            ".product-card__price, .product-card__price-per-unit, .price"
        )
        precio = (
            precio_elem.get_text(strip=True)
            if precio_elem
            else "Precio no encontrado"
        )

        if nombre != "Nombre no encontrado":
            productos.append({"producto": nombre, "precio": precio})

    print(f"\n--- LISTA DE PRODUCTOS ({len(productos)}) ---")
    for prod in productos:
        print(f"• {prod['producto']} -> {prod['precio']}")


if __name__ == "__main__":
    url_target = "https://www.carrefour.es/supermercado/el-mercado/cat20002/c"
    extraer_productos_carrefour(url_target)