import pandas as pd
from typing import List
from models import Phone

class DataExporter:
    """Verileri farklı formatlarda dışa aktaran sınıf."""
    def __init__(self, data: List[Phone]):
        self.data = data

    def to_dataframe(self) -> pd.DataFrame:
        """Phone nesnelerini dict nesnelerine dönüştürüp Pandas Dataframe yapar."""
        records = [phone.to_dict() for phone in self.data]
        return pd.DataFrame(records)

    def export_to_csv(self, filename: str):
        """Dataframe'i CSV olarak kaydeder."""
        df = self.to_dataframe()
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"[Exporter] Veriler {filename} olarak başarıyla dışa aktarıldı!")
