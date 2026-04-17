from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class PriceHistory:
    """Belirli bir ürünün seçili gündeki fiyatını temsil eden sınıf."""
    date: str
    price: float

@dataclass
class Product:
    """Tüm ürünler için genelleştirilmiş Base sınıf."""
    product_id: str
    name: str
    brand: str
    category: str
    current_price: float
    url: str

    def get_info(self) -> str:
        return f"{self.brand} {self.name} - {self.current_price} TL"

@dataclass
class Phone(Product):
    """Phone sınıfı: Product'tan kalıtım alır ve telefonlara has ekstra özellikler (ödev gereği) içerir."""
    ram: Optional[str] = None
    storage: Optional[str] = None
    battery: Optional[str] = None
    price_history: List[PriceHistory] = field(default_factory=list)

    def __post_init__(self):
        # Kategori alanı base sınıfta zorunlu ancak biz Phone ürettiğimiz için burada sabitleyebiliriz.
        self.category = "Telefon"

    def add_price_history(self, date: str, price: float):
        """Telefon objesi için fiyat geçmişine veri ekleme metodu."""
        self.price_history.append(PriceHistory(date=date, price=price))

    def get_latest_trend(self) -> str:
        """Son fiyat değişimi analizini döndürür (Polymorphism / Extra method)"""
        if len(self.price_history) >= 2:
            last = self.price_history[-1].price
            prev = self.price_history[-2].price
            diff = last - prev
            trend = "Arttı" if diff > 0 else "Düştü" if diff < 0 else "Değişmedi"
            return f"Son fiyat {trend} ({abs(diff)} TL)"
        return "Yeterli geçmiş veri yok."

    def to_dict(self):
        """Telefon ve ait olduğu fiyat bilgilerini serileştirmek için metot."""
        result = {
            "ID": self.product_id,
            "Marka": self.brand,
            "Model": self.name,
            "Fiyat (TL)": self.current_price,
            "RAM": self.ram,
            "Hafiza": self.storage,
            "Batarya": self.battery,
            "URL": self.url,
            "Kategori": self.category,
        }
        # Fiyat geçmişi detaylarını ayrı kolonlar olarak ekle
        for entry in self.price_history:
            result[f"Fiyat_{entry.date}"] = entry.price
        return result
