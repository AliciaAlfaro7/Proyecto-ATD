
#mercadona
import csv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

URL = "https://tienda.mercadona.es"
CODIGO_POSTAL = "46005"

driver = webdriver.Chrome()
driver.maximize_window()
wait = WebDriverWait(driver, 15)

driver.get(URL)

# 1. Aceptar cookies
wait.until(EC.element_to_be_clickable(
    (By.XPATH, "//button[contains(normalize-space(), 'Aceptar')]"))).click()

# 2. Código postal
campo_cp = wait.until(EC.element_to_be_clickable(
    (By.CSS_SELECTOR, 'input[aria-label="Código postal"]')))
campo_cp.click()
campo_cp.send_keys(CODIGO_POSTAL)

# 3. Entrar
wait.until(EC.element_to_be_clickable(
    (By.XPATH, "//button[contains(normalize-space(), 'Continuar')]"))).click()

# 4. Categorías
wait.until(EC.element_to_be_clickable(
    (By.CSS_SELECTOR, 'a[href="/categories"]'))).click()

# 5. Agua y refrescos
wait.until(EC.element_to_be_clickable(
    (By.XPATH, "//*[self::button or self::a][contains(normalize-space(), 'Agua y refrescos')]"))).click()

# 6. Agua (id=156)
wait.until(EC.element_to_be_clickable((By.ID, "156"))).click()

# 7. Esperar a los productos
wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.product-cell")))

productos = driver.find_elements(By.CSS_SELECTOR, "div.product-cell")
filas = []

for p in productos:
    nombres = p.find_elements(By.CSS_SELECTOR, 'h4[data-testid="product-cell-name"]')
    nombre = nombres[0].get_attribute("textContent").strip() if nombres else ""

    precios = p.find_elements(By.CSS_SELECTOR, 'p[data-testid="product-price"]')
    precio = precios[0].get_attribute("textContent").strip() if precios else ""

    spans = p.find_elements(By.CSS_SELECTOR, 'div.product-format span[aria-hidden="true"]')
    tamano = " ".join(s.get_attribute("textContent").strip() for s in spans).strip()

    filas.append([nombre, precio, tamano, "mercadona"])

print(*[" | ".join(f) for f in filas], sep="\n")

with open("mercadona_agua.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f, delimiter=";")
    writer.writerow(["nombre_producto", "precio", "tamaño_cantidad", "mercado"])
    writer.writerows(filas)

print(f"{len(filas)} productos guardados")
driver.quit()