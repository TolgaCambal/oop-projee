export interface SalesData {
  Siparis_Tarihi: string;
  Sehir: string;
  Bolge: string;
  Kategori: string;
  Alt_Kategori: string;
  Segment: string;
  Ciro: number;
  Kar: number;
  Adet: number;
  Urun_Adi: string;
}

export interface FilterState {
  year: string;
  region: string;
  category: string;
}

export interface KPI {
  totalRevenue: number;
  totalProfit: number;
  totalQuantity: number;
  profitMargin: number;
}
