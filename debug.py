"""
Debug aracı: Vatan Bilgisayar arama sayfasının HTML yapısını 
incelemek ve CSS seçicilerini doğrulamak için kullanılır.
"""
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time

opts = Options()
opts.add_argument('--headless')
driver = webdriver.Chrome(options=opts)

# Vatan Bilgisayar arama sayfasına git
driver.get('https://www.vatanbilgisayar.com/arama/apple%20telefon/')

time.sleep(3)
html = driver.page_source
with open('debug.html', 'w', encoding='utf-8') as f:
    f.write(html)
driver.quit()
print(f"Debug HTML kaydedildi, uzunluk: {len(html)} karakter")
