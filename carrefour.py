#Carrefour
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

driver = webdriver.Chrome()
driver.set_window_size(375, 812) 
wait = WebDriverWait(driver, 10)
driver.get("https://www.carrefour.es/supermercado/frescos/cat20002/c")

#COOKIES
boton_cookies = wait.until(EC.element_to_be_clickable((By.ID, "onetrust-accept-btn-handler")))
boton_cookies.click()
print("Cookies aceptadas\n")

#MENU
boton_cruz = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".icon-cross-thin")))
boton_cruz.click()
print("Cerrado mis productos\n")

time.sleep(6)
driver.quit()