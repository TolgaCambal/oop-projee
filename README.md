# Telefon Fiyat Analizi (Web Scraping ve Veri Analizi)

Bu proje, Nesne Yönelimli Programlama (OOP) ve Web Scraping teknikleri kullanılarak e-ticaret sitelerindeki (Vatan Bilgisayar) güncel akıllı telefon fiyatlarının çekilmesi, temizlenmesi ve analiz edilmesi amacıyla geliştirilmiştir.

## 📌 Proje Önerisi İçeriği

### 1. Kullanılacak Web Sitesi (Web Scraping Modülü)
Veriler herhangi bir hazır veri setinden **alınmamıştır**. Canlı ve güncel veriler için **Vatan Bilgisayar** (`https://www.vatanbilgisayar.com/`) arama sayfalarından Python, Selenium ve BeautifulSoup kullanılarak dinamik olarak toplanmaktadır. Cloudflare ve Bot korumalarına karşı Fallback (önbellekleme) mekanizmalarıOOP mimarisiyle projeye entegre edilmiştir.

### 2. Çekilen Veriler
Scraping işlemi sonrasında şu veriler elde edilmektedir:
- **Marka ve Model:** Telefonun markası (Apple, Samsung, Xiaomi vb.) ve tam ürün adı.
- **Canlı Fiyat Tablosu:** Web sitesindeki string fiyat (örn: "43.499 TL") sayısal float (43499.0) birime çevrilerek.
- **Teknik Detaylar (Kısmi Fallback/Mock):** RAM, Depolama (Storage) ve Batarya kapasitesi. 
- **Fiyat Geçmişi:** Fiyat değişim trendini görmek üzere (OOP modeli üzerinden).

Veriler son olarak `phones_data.csv` sistemine aktarılır.

### 3. Yapılacak Analizler
Toplanan veriler Streamlit arayüzü ile analiz edilmektedir:
- **Pazar Dağılımı ve Marka Payı Analizi:** Hangi markanın pazarda ne kadar model çeşitliliği bulunduğunu veya ortalama fiyat profilini gösteren analizler.
- **Fiyat-Performans Kıyaslaması:** Cihazların fiyatları ile donanım (RAM/Hafıza) özellikleri arasındaki ilişkinin görselleştirilmesi.
- **Bütçe ve KPI (Temel Performans Göstergeleri) Analizleri:** Sistemde yer alan en ucuz, en pahalı cihazların veya pazar ortalama maliyetlerinin matematiksel analizi.

### 4. Projenin Amacı ve Araştırma Sorusu
**Projenin Amacı:**
Tüketicilerin güncel piyasa koşullarında akıllı telefon satın alırken en doğru bütçe planlamasını ve marka bazlı fiyat karşılaştırmasını yapabilmesi için karar destekleyici bir sistem sunmaktır.

**Araştırma Sorusu:**
> *"Farklı marka ve modellerin Türkiye piyasasındaki güncel fiyat dağılımı nasıldır ve tüketiciler belirli bir bütçe ile hangi donanım seviyelerine ulaşabilir?"*

---

## 🛠️ Teknik Gereklilikler ve Karşılıkları
✔ **Web Scraping:** `scraper.py` (Selenium + BeautifulSoup ile yapıldı)  
✔ **Veri Temizleme:** Fiyat manipülasyonu, boş değerlerin (NaN) Pandas ile işlenmesi.  
✔ **Veriyi Excel/CSV Kaydetme:** OOP modelleri üzerinden `exporter.py` sayesinde CSV çıktısı alınıyor.  
✔ **En Az 3 Farklı Görselleştirme:** Streamlit arayüzünde Altair kullanılarak (Bar, Pie, Scatter) grafikler sunulmuştur.  
✔ **Streamlit Arayüzü:** `streamlit_app.py` üzerinde dinamik grafikler ve veri çekme otomasyonu.  
✔ **Hata Yönetimi (Try-Except):** WAF bot tespitlerinde, eksik verilerde ve uygulama çökmelerinde kullanıcı dostu Try-Except mekanizmaları kurulmuştur.

## 🚀 Kurulum ve Çalıştırma
```bash
# Gerekli kütüphanelerin yüklenmesi
pip install -r requirements.txt

# Streamlit arayüzünün başlatılması
streamlit run streamlit_app.py
```
