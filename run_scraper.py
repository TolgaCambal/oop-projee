from scraper import VatanPhoneScraper
from exporter import DataExporter

def main():
    print("="*60)
    print("OOP Tabanlı Vatan Bilgisayar Scraper Başlatılıyor...")
    print("="*60)

    brands_to_track = ["Apple", "Samsung", "Xiaomi", "Huawei", "Oppo", "Vivo", "Realme", "Honor"]

    # Context Manager (with) kullanarak driver yaşam döngüsünü OOP'a devrediyoruz
    with VatanPhoneScraper(target_brands=brands_to_track, items_per_brand=5) as scraper:
        scraped_phones = scraper.scrape()

    print(f"\n{'='*60}")
    print(f"Toplam {len(scraped_phones)} adet cihaz verisi toplandı!")
    print(f"{'='*60}\n")

    for phone in scraped_phones:
        print(phone.get_info())
        print(phone.get_latest_trend())
        print("-" * 30)

    exporter = DataExporter(scraped_phones)
    exporter.export_to_csv("phones_data.csv")
    print("\nVeriler phones_data.csv dosyasına kaydedildi.")

if __name__ == "__main__":
    main()
