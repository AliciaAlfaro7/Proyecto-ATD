import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

driver = webdriver.Chrome()
driver.get("https://www.recetas.com/ingredientes/")
time.sleep(2)

boton_cookies = driver.find_element(By.CSS_SELECTOR, "button[data-ck='aceptar']")
boton_cookies.click()
print("Cookies aceptadas \n")
time.sleep(3)

#PRIMER INGREDIENTE
primer_ingrediente = driver.find_element(By.CSS_SELECTOR, ".lista-ingredientes a")
primer_ingrediente.click()
print("Ingrediente 1, lista de recetas:")
time.sleep(3)

#LISTA RECETAS 
tarjetas = driver.find_elements(By.CSS_SELECTOR, "article.tarjeta")

recetas = []
for tarjeta in tarjetas:
    titulo = tarjeta.find_element(By.CSS_SELECTOR, ".tarjeta__titulo").text
    enlace = tarjeta.find_element(
        By.CSS_SELECTOR, "a.tarjeta__enlace"
    ).get_attribute("href")
    recetas.append({"titulo": titulo, "enlace": enlace})
for r in recetas:
    print(f"- {r['titulo']}: {r['enlace']}")
print("\n")    
time.sleep(3)


# 4. RECORRER Y EXTRAER INGREDIENTES Y PASOS DE CADA RECETA
for i, receta in enumerate(recetas, 1):
    print(f"RECETA {i}/{len(recetas)}: {receta['titulo']}")
    print("\n")
    print("Lista de ingredientes:")
    #Ir directamente a la receta
    driver.get(receta["enlace"])

    #LISTA DE INGREDIENTES
    elementos_ingredientes = driver.find_elements(
        By.CSS_SELECTOR, ".lista-ing__item"
    )

    ingredientes_estructurados = []

    for item in elementos_ingredientes:
        cantidad = item.find_element(By.CSS_SELECTOR, ".cant").text.strip()
        unidad = item.find_element(By.CSS_SELECTOR, ".uni").text.strip()
        nombre = item.find_element(By.CSS_SELECTOR, ".nom").text.strip()

        ingredientes_estructurados.append(
            {"cantidad": cantidad, "unidad": unidad, "ingrediente": nombre}
        )

    print(ingredientes_estructurados)
    time.sleep(2)

    #PASOS RECETA
    elementos_pasos = driver.find_elements(By.CSS_SELECTOR, ".lista-pasos .paso")

    pasos_receta = []
    for paso in elementos_pasos:
        numero = paso.find_element(By.CSS_SELECTOR, ".paso__n").text.strip()
        texto = paso.find_element(By.CSS_SELECTOR, ".paso__txt").text.strip()
        pasos_receta.append(f"Paso {numero}: {texto}")

    print("\n--- Pasos de la Receta ---")
    for paso in pasos_receta:
        print(paso)
    
    print("\n")
    time.sleep(3)

driver.quit()
print("Proceso finalizado con éxito.")