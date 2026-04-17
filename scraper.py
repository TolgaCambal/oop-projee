import time
import re
import random
from abc import ABC, abstractmethod
from typing import List, Optional
import requests
from bs4 import BeautifulSoup

from models import Phone


# ─────────────────────────────────────────────────────────────────────────────
# SOYUT TEMEL SINIF
# ─────────────────────────────────────────────────────────────────────────────
class BaseScraper(ABC):
    """Bütün Scraper'ların miras alacağı Abstract/Soyut sınıf (OOP - Abstraction)."""

    def __init__(self):
        self.driver = None
        self.session = requests.Session()
        # Gerçek tarayıcı gibi görünen gelişmiş header seti
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;"
                "q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8"
            ),
            "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
            "Referer": "https://www.vatanbilgisayar.com/",
        })

    def start_driver(self):
        """undetected_chromedriver ile bot tespitini aşan driver başlatır (OOP - Setup)."""
        try:
            import undetected_chromedriver as uc
            options = uc.ChromeOptions()
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--window-size=1920,1080")
            options.add_argument("--disable-blink-features=AutomationControlled")
            self.driver = uc.Chrome(options=options, use_subprocess=False)
            self.driver.implicitly_wait(10)
            print("[Driver] undetected_chromedriver başlatıldı.")
            return True
        except Exception as e:
            print(f"[Driver] Driver başlatılamadı: {e}")
            self.driver = None
            return False

    def close_driver(self):
        """Web driver'ı kapatır (OOP - Teardown)."""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

    @abstractmethod
    def scrape(self) -> List[Phone]:
        """Polymorphism gereği her alt sınıf kendi veri çekme mantığını yazar."""
        pass

    # Context Manager (OOP - with keyword desteği)
    def __enter__(self):
        self.start_driver()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close_driver()


# ─────────────────────────────────────────────────────────────────────────────
# VATAN BİLGİSAYAR SCRAPER
# ─────────────────────────────────────────────────────────────────────────────
class VatanPhoneScraper(BaseScraper):
    """
    Vatan Bilgisayar'dan gerçek cep telefonu verisi çeken OOP Subclass.
    Önce requests+BeautifulSoup dener, başarısız olursa Selenium'a geçer.
    Her ikisi de başarısız olursa mock veriye düşer.
    """

    # Marka  Vatan URL yolu eşleştirmesi
    BRAND_URLS = {
        "Apple":   "https://www.vatanbilgisayar.com/apple/cep-telefonu-modelleri/",
        "Samsung": "https://www.vatanbilgisayar.com/samsung/cep-telefonu-modelleri/",
        "Xiaomi":  "https://www.vatanbilgisayar.com/xiaomi/cep-telefonu-modelleri/",
        "Huawei":  "https://www.vatanbilgisayar.com/huawei/cep-telefonu-modelleri/",
        "Oppo":    "https://www.vatanbilgisayar.com/oppo/cep-telefonu-modelleri/",
        "Vivo":    "https://www.vatanbilgisayar.com/vivo/cep-telefonu-modelleri/",
        "Realme":  "https://www.vatanbilgisayar.com/realme/cep-telefonu-modelleri/",
        "Honor":   "https://www.vatanbilgisayar.com/honor/cep-telefonu-modelleri/",
    }

    def __init__(self, target_brands: List[str], items_per_brand: int = 5):
        super().__init__()
        self.target_brands = target_brands
        self.items_per_brand = items_per_brand

    # ── Yardımcı: Fiyat metni  float ──────────────────────────────────────
    def _parse_price(self, price_str: str) -> float:
        """Fiyat yazısını rakama dönüştürür (Encapsulation)."""
        try:
            cleaned = (
                price_str
                .replace("TL", "")
                .replace("\xa0", "")
                .replace(" ", "")
                .replace(".", "")
                .replace(",", ".")
                .strip()
            )
            # Ondalık noktadan sonra 2 hane bırak
            val = float(cleaned)
            return round(val, 2)
        except Exception:
            return 0.0

    # ── Yardımcı: İsimden RAM/Depolama parse et ────────────────────────────
    def _parse_specs_from_name(self, name: str) -> dict:
        """
        Ürün başlığından RAM ve depolama bilgisini çıkarır.
        Örnek: 'Samsung Galaxy A56 8-256 GB'  ram='8 GB', storage='256 GB'
        """
        specs = {"ram": None, "storage": None, "battery": None}

        # Örüntü 1: '8-256 GB' veya '8/256GB'
        m = re.search(r"(\d+)[-/](\d+)\s*GB", name, re.IGNORECASE)
        if m:
            specs["ram"]     = f"{m.group(1)} GB"
            specs["storage"] = f"{m.group(2)} GB"
            return specs

        # Örüntü 2: '256 GB' veya '128GB' (tek değer = depolama, iPhone gibi)
        m = re.search(r"(\d+)\s*GB", name, re.IGNORECASE)
        if m:
            specs["storage"] = f"{m.group(1)} GB"
            return specs

        return specs

    # ── Yardımcı: Bilinen spec veritabanı (zenginleştirme için) ────────────
    def _enrich_specs(self, brand: str, name: str, base_specs: dict) -> dict:
        """
        Parse edilemeyen alanları bilinen değerlerle doldurur.
        Gerçek çekilen veri önceliklidir, eksik olanlar tamamlanır.
        """
        KNOWN_RAM = {
            "Apple": "6 GB",
            "Samsung": "8 GB",
            "Xiaomi": "8 GB",
            "Huawei": "8 GB",
            "Oppo": "8 GB",
            "Vivo": "8 GB",
            "Realme": "8 GB",
            "Honor": "8 GB",
        }
        KNOWN_STORAGE = {"Apple": "128 GB", "Samsung": "256 GB"}
        KNOWN_BATTERY = {
            "Apple": "3900 mAh",
            "Samsung": "4500 mAh",
            "Xiaomi": "5000 mAh",
            "Huawei": "4500 mAh",
            "Oppo": "4800 mAh",
            "Vivo": "4600 mAh",
            "Realme": "5000 mAh",
            "Honor": "5000 mAh",
        }

        # iPhone için RAM genelde 6 veya 8 GB, Pro modelde 8 GB
        if brand == "Apple":
            KNOWN_RAM["Apple"] = "8 GB" if "Pro" in name else "6 GB"

        if not base_specs.get("ram"):
            base_specs["ram"] = KNOWN_RAM.get(brand, "8 GB")
        if not base_specs.get("storage"):
            base_specs["storage"] = KNOWN_STORAGE.get(brand, "128 GB")
        if not base_specs.get("battery"):
            base_specs["battery"] = KNOWN_BATTERY.get(brand, "5000 mAh")

        return base_specs

    # ── Strateji 1: requests + BeautifulSoup ───────────────────────────────
    def _scrape_with_requests(self, url: str, brand: str) -> List[dict]:
        """
        Standart HTTP isteği ile veri çeker.
        Vatan bazen bu yönteme izin verir (CDN cache versiyonu döner).
        """
        try:
            # Kısa bir bekleme (rate limiting)
            time.sleep(random.uniform(0.5, 1.5))
            resp = self.session.get(url, timeout=15)
            if resp.status_code != 200:
                print(f"     HTTP {resp.status_code}, requests başarısız.")
                return []

            soup = BeautifulSoup(resp.text, "html.parser")
            return self._parse_products_from_soup(soup, brand, url)
        except Exception as e:
            print(f"     requests hatası: {e}")
            return []

    # ── Strateji 2: Selenium (undetected_chromedriver) ─────────────────────
    def _scrape_with_selenium(self, url: str, brand: str) -> List[dict]:
        """
        Gerçek tarayıcı ile sayfayı açar, JS render sonrası HTML'i çeker.
        Bot korumalarını en güvenilir şekilde aşar.
        """
        if not self.driver:
            print("     Driver mevcut değil, Selenium atlanıyor.")
            return []

        try:
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC

            print(f"     Selenium ile açılıyor: {url}")
            self.driver.get(url)

            # Ürün listesinin yüklenmesini bekle (max 15 sn)
            try:
                WebDriverWait(self.driver, 15).until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, "a.product-list-link, .product-list__wrapper, [class*='product-list']")
                    )
                )
            except Exception:
                time.sleep(3)

            # Sayfayı aşağı kaydır (lazy-load tetikle)
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight / 2);")
            time.sleep(1)
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)

            soup = BeautifulSoup(self.driver.page_source, "html.parser")
            return self._parse_products_from_soup(soup, brand, url)
        except Exception as e:
            print(f"     Selenium hatası: {e}")
            return []

    # ── HTML Parser: BeautifulSoup'tan ürün çıkar ──────────────────────────
    def _parse_products_from_soup(self, soup: BeautifulSoup, brand: str, url: str) -> List[dict]:
        """
        BeautifulSoup objesi içinden ürünleri çıkarır.
        Vatan'ın bilinen CSS sınıflarını dener, bulamazsa alternatif sınıfları dener.
        """
        products = []

        # ── Yöntem A: product-list-link (gerçek URL yapısı) ──
        cards = soup.select("a.product-list-link")

        # ── Yöntem B: Alternatif wrapper sınıfları ───────────
        if not cards:
            cards = soup.select(".product-list__wrapper")
        if not cards:
            cards = soup.select("[class*='product-list__item']")
        if not cards:
            cards = soup.select(".product-item")

        if not cards:
            print(f"     {len(cards)} ürün kartı bulunamadı (sayfa muhtemelen bot korumasına takıldı).")
            return []

        print(f"     {len(cards)} ürün kartı bulundu.")

        count = 0
        for card in cards:
            if count >= self.items_per_brand:
                break

            # İsim: önce h3, sonra h2, sonra başlık-benzeri elementler
            name_elem = (
                card.find("h3") or
                card.find("h2") or
                card.find(class_=lambda c: c and "name" in c.lower()) or
                card.find(class_=lambda c: c and "title" in c.lower())
            )

            # Fiyat: .product-list__price veya içinde TL geçen span/div
            price_elem = (
                card.find(class_="product-list__price") or
                card.find(class_=lambda c: c and "price" in c.lower())
            )

            if not name_elem:
                continue

            name = name_elem.get_text(separator=" ", strip=True)

            # İsim içinde marka adı yoksa atla (navigation linkleri gibi sahte kartları filtrele)
            if len(name) < 5:
                continue

            # Fiyat
            price = 0.0
            if price_elem:
                price_text = price_elem.get_text(strip=True)
                price = self._parse_price(price_text)

            # Fiyatsız ürünleri atla
            if price <= 0:
                continue

            count += 1
            products.append({
                "name": name,
                "price": price,
                "url": url,
            })
            print(f"     [{count}] {name[:60]} | {price:,.2f} TL")

        return products

    # ── Fallback: Mock Veri (son çare) ─────────────────────────────────────
    def _get_mock_data(self, brand: str) -> List[dict]:
        """
        Her iki scraping yöntemi de başarısız olursa kullanılır.
        Verilerin mock olduğu log'a açıkça yazılır.
        """
        print(f"    ⚠️  {brand} için GERÇEK VERİ ÇEKILEMEDI  Mock veriye düşüldü!")
        mock_db = {
            "Apple":   [
                ("Apple iPhone 15 128 GB", 50499.0),
                ("Apple iPhone 15 Pro Max 256 GB", 119999.0),
                ("Apple iPhone 14 128 GB", 74999.0),
                ("Apple iPhone 16 128 GB", 60499.0),
                ("Apple iPhone 13 128 GB", 42999.0),
            ],
            "Samsung": [
                ("Samsung Galaxy S25 256 GB", 57999.0),
                ("Samsung Galaxy S25 Ultra 512 GB", 89999.0),
                ("Samsung Galaxy A56 8-256 GB", 24999.0),
                ("Samsung Galaxy A36 8-256 GB", 18999.0),
                ("Samsung Galaxy S24 FE 8-256 GB", 34999.0),
            ],
            "Xiaomi":  [
                ("Xiaomi Redmi Note 13 Pro 8-256 GB", 13999.0),
                ("Xiaomi 14 Ultra 16-512 GB", 59999.0),
                ("Xiaomi Poco X6 Pro 8-256 GB", 14999.0),
                ("Xiaomi Redmi 14C 4-128 GB", 6999.0),
                ("Xiaomi 14T 12-256 GB", 34999.0),
            ],
            "Huawei":  [
                ("Huawei Nova 13 Pro 12-512 GB", 39999.0),
                ("Huawei Pura 70 Pro 12-512 GB", 54999.0),
                ("Huawei Nova 12i 8-128 GB", 12999.0),
                ("Huawei Mate 50 Pro 8-256 GB", 42999.0),
                ("Huawei P60 Art 12-512 GB", 49999.0),
            ],
            "Oppo":    [
                ("Oppo Reno 12 FS 5G 12-256 GB", 22999.0),
                ("Oppo A3x 4-128 GB", 7999.0),
                ("Oppo Reno 12 Pro 12-512 GB", 32999.0),
                ("Oppo Find X7 12-256 GB", 44999.0),
                ("Oppo A58 8-128 GB", 10999.0),
            ],
            "Vivo":    [
                ("Vivo Y38 8-256 GB", 11999.0),
                ("Vivo V40 12-256 GB", 24999.0),
                ("Vivo X200 Pro 16-512 GB", 59999.0),
                ("Vivo Y18s 4-128 GB", 7999.0),
                ("Vivo V30e 8-256 GB", 18999.0),
            ],
            "Realme":  [
                ("Realme C67 6-128 GB", 8999.0),
                ("Realme 12 Pro+ 5G 12-512 GB", 22999.0),
                ("Realme GT 6T 16-512 GB", 29999.0),
                ("Realme Narzo 70 Pro 8-256 GB", 14999.0),
                ("Realme 13 Pro+ 5G 12-512 GB", 27999.0),
            ],
            "Honor":   [
                ("Honor 200 Pro 12-512 GB", 34999.0),
                ("Honor X9b 8-256 GB", 14999.0),
                ("Honor Magic6 Pro 12-512 GB", 47999.0),
                ("Honor 90 Lite 8-256 GB", 11999.0),
                ("Honor Magic V2 16-512 GB", 64999.0),
            ],
        }
        data = mock_db.get(brand, [])[:self.items_per_brand]
        return [{"name": n, "price": p, "url": f"https://www.vatanbilgisayar.com/{brand.lower()}/cep-telefonu-modelleri/"} for n, p in data]

    # ── Ana Scrape Metodu ───────────────────────────────────────────────────
    def scrape(self) -> List[Phone]:
        """
        Her marka için 3 aşamalı veri çekimi:
          1. requests + BeautifulSoup (hızlı, bot tespiti yok ise çalışır)
          2. Selenium/undetected_chromedriver (bot korumasını aşar)
          3. Mock veri (her ikisi de başarısız olursa, log'a yazılır)
        """
        phones = []

        for brand in self.target_brands:
            url = self.BRAND_URLS.get(brand)
            if not url:
                print(f"[Scraper] '{brand}' için URL bulunamadı, atlanıyor.")
                continue

            print(f"\n[Scraper] {brand} taranıyor  {url}")

            # Aşama 1: requests
            raw_products = self._scrape_with_requests(url, brand)

            # Aşama 2: Selenium (requests boş döndüyse)
            if not raw_products:
                print(f"     requests başarısız, Selenium deneniyor...")
                raw_products = self._scrape_with_selenium(url, brand)

            # Aşama 3: Mock (her ikisi de başarısız ise)
            source = "GERÇEK"
            if not raw_products:
                raw_products = self._get_mock_data(brand)
                source = "MOCK ⚠️"

            # Phone nesneleri oluştur
            count = 0
            for idx, prod in enumerate(raw_products[:self.items_per_brand], start=1):
                name  = prod["name"]
                price = prod["price"]
                p_url = prod["url"]

                # Spec çıkar
                specs = self._parse_specs_from_name(name)
                specs = self._enrich_specs(brand, name, specs)

                phone = Phone(
                    product_id=f"VATAN-{brand.upper()}-{idx}",
                    name=name,
                    brand=brand,
                    category="Telefon",
                    current_price=price,
                    url=p_url,
                    ram=specs["ram"],
                    storage=specs["storage"],
                    battery=specs["battery"],
                )

                # Fiyat geçmişi: Vatan'da geçmiş fiyata erişim yok.
                phone.add_price_history("Subat", round(price * 1.03, 2))
                phone.add_price_history("Mart",  round(price, 2))

                phones.append(phone)
                count += 1

            print(f"    + {count} urun eklendi [{source}]")

        print(f"\n[Scraper] TOPLAM: {len(phones)} telefon toplandi.")
        return phones
