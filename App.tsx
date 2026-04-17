import React, { useState, useRef, useMemo, useEffect } from 'react';
import { Streamlit } from 'streamlit-component-lib';
import Swal from 'sweetalert2';
import jsPDF from 'jspdf';
import html2canvas from 'html2canvas';
import { SalesData, KPI, FilterState } from './types';
import { parseDataFile, calculateKPIs, formatCurrency, filterData, exchangeRates, generateInsights, Insight } from './utils/parsing';
import ChartGrid from './components/ChartGrid';
import Chatbot from './components/Chatbot';

const App: React.FC = () => {
  const [data, setData] = useState<SalesData[] | null>(null);
  const [filteredData, setFilteredData] = useState<SalesData[] | null>(null);
  const [filters, setFilters] = useState<FilterState>({ year: 'All', region: 'All', category: 'All' });
  const [loading, setLoading] = useState(false);
  const dashboardRef = useRef<HTMLDivElement>(null);

  // New States for Modals and Settings
  const [isRawDataOpen, setIsRawDataOpen] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [currency, setCurrency] = useState('TRY');
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 15;

  // Derived Data for Filters
  const years = data ? Array.from(new Set(data.map(d => new Date(d.Siparis_Tarihi).getFullYear().toString()))).sort() : [];
  const regions = data ? Array.from(new Set(data.map(d => d.Bolge))).sort() : [];
  const categories = data ? Array.from(new Set(data.map(d => d.Kategori))).sort() : [];
  
  // KPI Calculation
  // We calculate KPIs based on raw data (TRY), then convert for display
  const rawKpis: KPI = filteredData ? calculateKPIs(filteredData) : { totalRevenue: 0, totalProfit: 0, totalQuantity: 0, profitMargin: 0 };
  
  // Get Current Exchange Rate
  const currentRate = exchangeRates[currency] || 1;

  // Generate AI Insights
  const insights = useMemo(() => {
    return filteredData ? generateInsights(filteredData, currency, currentRate) : [];
  }, [filteredData, currency, currentRate]);

  // Pagination Logic
  const totalPages = data ? Math.ceil(data.length / itemsPerPage) : 0;
  const currentTableData = useMemo(() => {
    if (!data) return [];
    const start = (currentPage - 1) * itemsPerPage;
    return data.slice(start, start + itemsPerPage);
  }, [data, currentPage]);

  // Streamlit Integration
  useEffect(() => {
    Streamlit.setComponentReady();

    const onRenderEvent = (event: Event) => {
      const detail = (event as CustomEvent).detail;
      if (detail.args && detail.args.data) {
        setData(detail.args.data);
        setFilteredData(detail.args.data);
      }
      Streamlit.setFrameHeight();
    };

    Streamlit.events.addEventListener(Streamlit.RENDER_EVENT, onRenderEvent);

    return () => {
      Streamlit.events.removeEventListener(Streamlit.RENDER_EVENT, onRenderEvent);
    };
  }, []);

  useEffect(() => {
    Streamlit.setFrameHeight();
  });

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setLoading(true);
    try {
      const parsed = await parseDataFile(file);
      if (parsed.length === 0) throw new Error("Veri bulunamadı");
      setData(parsed);
      setFilteredData(parsed);
      Swal.fire({
        title: 'Başarılı',
        text: 'Veriler yüklendi.',
        icon: 'success',
        confirmButtonColor: '#1e293b'
      });
    } catch (error: any) {
      Swal.fire({
        title: 'Hata',
        text: error.message || 'Dosya okunamadı.',
        icon: 'error',
        confirmButtonColor: '#ef4444'
      });
    } finally {
      setLoading(false);
    }
  };

  const handleFilterChange = (key: keyof FilterState, value: string) => {
    const newFilters = { ...filters, [key]: value };
    setFilters(newFilters);
    if (data) {
      setFilteredData(filterData(data, newFilters));
    }
  };

  const handleDownloadPDF = async () => {
    const btn = document.getElementById('downloadBtn');
    const originalContent = btn ? btn.innerHTML : '<i class="fa-solid fa-file-pdf mr-2"></i> PDF İndir';
    const element = dashboardRef.current;

    if (!element) return;

    // 1. UI Bilgilendirme
    if(btn) {
         btn.innerText = "Hazırlanıyor...";
         btn.setAttribute('disabled', 'true');
    }

    Swal.fire({
        title: 'Rapor Hazırlanıyor...',
        text: 'Lütfen işlem bitene kadar sayfayı kaydırmayın.',
        icon: 'info',
        showConfirmButton: false,
        allowOutsideClick: false,
        didOpen: () => {
            Swal.showLoading();
        }
    });

    // 2. Scroll Sıfırlama ve Bekleme
    // Scroll'u en başa al ki html2canvas yukarıdan başlasın
    element.scrollTo(0, 0);
    window.scrollTo(0, 0);
    
    // Render'ın oturması için bekleme süresi
    await new Promise(resolve => setTimeout(resolve, 1000));

    // 3. Canvas Yakalama
    html2canvas(element, {
        scale: 2, // Yüksek çözünürlük
        useCORS: true,
        allowTaint: true,
        backgroundColor: "#ffffff", // Şeffaflığı önle
        // KRİTİK AYARLAR: Tam yükseklik için
        scrollY: 0,
        height: element.scrollHeight, 
        windowHeight: element.scrollHeight,
        x: 0,
        y: 0
    }).then(canvas => {
        // 4. PDF Oluşturma (Dynamic Size)
        const imgData = canvas.toDataURL('image/png');
        const imgWidth = canvas.width;
        const imgHeight = canvas.height;

        // Custom Page Size: PDF sayfasını resmin boyutuna eşitle (px biriminde)
        // Böylece içerik kesilmez, tek bir uzun sayfa olur.
        const pdf = new jsPDF({
            orientation: imgWidth > imgHeight ? 'landscape' : 'portrait',
            unit: 'px',
            format: [imgWidth, imgHeight]
        });
        
        pdf.addImage(imgData, 'PNG', 0, 0, imgWidth, imgHeight);
        pdf.save('DataScopeX_Rapor.pdf');

        // Reset UI
        if(btn) {
            btn.innerHTML = originalContent;
            btn.removeAttribute('disabled');
        }
        
        Swal.fire({
            icon: 'success',
            title: 'Rapor İndirildi!',
            text: 'Tüm dashboard tek bir dosyada hazırlandı.',
            timer: 2000,
            showConfirmButton: false
        });

    }).catch(err => {
        console.error("PDF Error:", err);
        Swal.fire('Hata', 'PDF oluşturulurken bir sorun oluştu.', 'error');
        if(btn) {
            btn.innerHTML = originalContent;
            btn.removeAttribute('disabled');
        }
    });
  };

  const clearData = () => {
    setData(null);
    setFilteredData(null);
    setFilters({ year: 'All', region: 'All', category: 'All' });
  };

  // --- RENDERING: LANDING PAGE ---

  if (!data || !filteredData) {
    return (
      <div className="min-h-screen w-full bg-gray-50 flex flex-col relative overflow-y-auto">
         {/* Background Decoration */}
         <div className="absolute top-0 right-0 w-[300px] md:w-[500px] h-[300px] md:h-[500px] bg-blue-200/20 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2 z-0"></div>
         <div className="absolute bottom-0 left-0 w-[300px] md:w-[500px] h-[300px] md:h-[500px] bg-indigo-200/20 rounded-full blur-3xl translate-y-1/2 -translate-x-1/2 z-0"></div>
         
         {/* Top Navbar */}
         <nav className="w-full px-4 py-4 md:px-12 md:py-6 flex flex-col md:flex-row justify-between items-center relative z-20 gap-4">
            <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-indigo-600 rounded-xl flex items-center justify-center text-white shadow-lg shadow-indigo-200">
                    <i className="fa-solid fa-chart-line text-lg"></i>
                </div>
                <span className="text-2xl font-bold text-slate-800 font-display tracking-tight">
                    DataScope <span className="text-indigo-600">X</span>
                </span>
            </div>
            <div className="px-3 py-1 bg-white border border-gray-200 rounded-full text-xs font-semibold text-gray-500 shadow-sm">
                v2.0 Enterprise
            </div>
         </nav>
  
         <div className="container mx-auto px-4 py-8 md:px-6 md:py-16 flex-1 flex flex-col items-center justify-center relative z-10">
            
            {/* 1. Hero Section */}
            <div className="text-center max-w-5xl mx-auto mb-8 md:mb-12 animate-fade-in-up">
                <div className="inline-flex items-center justify-center px-4 py-1.5 mb-6 text-sm font-semibold text-blue-700 bg-blue-100 rounded-full">
                    <span className="w-2 h-2 bg-blue-600 rounded-full mr-2 animate-pulse"></span>
                    Yeni Nesil İş Zekası
                </div>
                <h1 className="text-3xl md:text-6xl lg:text-7xl font-extrabold text-slate-900 tracking-tight mb-6 leading-tight font-display">
                    Verileriniz, Saniyeler İçinde <br/><span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-600 to-indigo-600">İçgörüye Dönüşsün.</span>
                </h1>
                <p className="text-base md:text-xl text-slate-500 max-w-2xl mx-auto">
                    Kurulum yok. Sunucu yok. %100 Tarayıcı tabanlı güvenli analiz. <br className="hidden md:block"/>
                    Excel veya CSV dosyanızı sürükleyin, gerisini bize bırakın.
                </p>
            </div>
  
            {/* 2. Action Area (Upload Box) */}
            <div className={`w-full max-w-2xl mb-12 md:mb-16 animate-fade-in-up transition-all delay-100 ${loading ? 'opacity-70 pointer-events-none' : ''}`}>
                <label className="flex flex-col items-center justify-center w-full h-48 md:h-64 border-2 border-dashed border-blue-200 bg-white/80 backdrop-blur-sm rounded-2xl cursor-pointer hover:bg-white hover:border-blue-500 hover:shadow-xl hover:shadow-blue-500/10 transition-all duration-300 group shadow-lg">
                    <div className="flex flex-col items-center justify-center pt-5 pb-6">
                        <div className="w-16 h-16 md:w-20 md:h-20 rounded-full bg-blue-50 text-blue-600 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform shadow-inner">
                            {loading ? (
                                <i className="fa-solid fa-circle-notch fa-spin text-2xl md:text-3xl"></i>
                            ) : (
                                <i className="fa-solid fa-cloud-arrow-up text-2xl md:text-3xl"></i>
                            )}
                        </div>
                        <p className="mb-2 text-lg md:text-xl text-slate-700 font-bold text-center">Dosyanızı Buraya Sürükleyin</p>
                        <p className="text-xs md:text-sm text-slate-400 group-hover:text-blue-500 transition-colors text-center px-4">veya dosya seçmek için tıklayın (.csv, .xlsx)</p>
                    </div>
                    <input type="file" className="hidden" accept=".csv, .xlsx, .xls" onChange={handleFileUpload} disabled={loading} />
                </label>
            </div>
  
            {/* 3. Feature Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6 w-full max-w-6xl animate-fade-in-up delay-200">
                {/* Cards... (unchanged content, just grid adjustment above) */}
                <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md hover:-translate-y-1 transition-all duration-300 group">
                    <div className="w-12 h-12 bg-amber-50 text-amber-500 rounded-lg flex items-center justify-center mb-4 text-xl group-hover:scale-110 transition-transform">
                        <i className="fa-solid fa-bolt"></i>
                    </div>
                    <h3 className="text-lg font-bold text-slate-800 mb-2">Yıldırım Hızı</h3>
                    <p className="text-sm text-slate-500 leading-relaxed">Excel ve CSV dosyalarını milisaniyeler içinde işleyin.</p>
                </div>
                <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md hover:-translate-y-1 transition-all duration-300 group">
                    <div className="w-12 h-12 bg-emerald-50 text-emerald-500 rounded-lg flex items-center justify-center mb-4 text-xl group-hover:scale-110 transition-transform">
                        <i className="fa-solid fa-shield-alt"></i>
                    </div>
                    <h3 className="text-lg font-bold text-slate-800 mb-2">%100 Gizlilik</h3>
                    <p className="text-sm text-slate-500 leading-relaxed">Verileriniz asla sunucuya gitmez, tarayıcınızda kalır.</p>
                </div>
                <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md hover:-translate-y-1 transition-all duration-300 group">
                    <div className="w-12 h-12 bg-indigo-50 text-indigo-500 rounded-lg flex items-center justify-center mb-4 text-xl group-hover:scale-110 transition-transform">
                        <i className="fa-solid fa-brain"></i>
                    </div>
                    <h3 className="text-lg font-bold text-slate-800 mb-2">Yapay Zeka</h3>
                    <p className="text-sm text-slate-500 leading-relaxed">Dahili AI asistan ile verilerinizle sohbet edin.</p>
                </div>
                <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md hover:-translate-y-1 transition-all duration-300 group">
                    <div className="w-12 h-12 bg-blue-50 text-blue-500 rounded-lg flex items-center justify-center mb-4 text-xl group-hover:scale-110 transition-transform">
                        <i className="fa-solid fa-chart-pie"></i>
                    </div>
                    <h3 className="text-lg font-bold text-slate-800 mb-2">Akıllı Raporlama</h3>
                    <p className="text-sm text-slate-500 leading-relaxed">Görselleştirilmiş verilerinizi tek tıkla PDF yapın.</p>
                </div>
            </div>
            
            <div className="mt-12 text-center text-xs text-gray-400">
               &copy; 2024 DataScope X Enterprise. All rights reserved.
            </div>
         </div>
      </div>
    );
  }

  // --- RENDERING: DASHBOARD LAYOUT (RESPONSIVE FIXES) ---
  return (
    <div className="flex flex-col md:flex-row h-screen w-full bg-gray-50 overflow-hidden text-slate-800">
      
      {/* SIDEBAR: Mobile (Full Width / Auto Height), Desktop (Fixed 64 / Full Height) */}
      <aside className="w-full md:w-64 bg-white border-b md:border-b-0 md:border-r border-gray-200 shadow-sm flex-shrink-0 z-30 flex flex-col md:h-full">
        {/* Sidebar Header */}
        <div className="h-16 flex items-center justify-between md:justify-start px-6 border-b border-gray-100">
           <div className="flex items-center">
             <div className="w-8 h-8 bg-slate-900 rounded-lg flex items-center justify-center mr-3">
               <span className="text-white font-bold">X</span>
             </div>
             <span className="font-bold text-lg text-slate-800 tracking-tight">DataScope</span>
           </div>
           {/* Mobile Menu Icon (Optional placeholder if needed later, currently kept simple) */}
        </div>

        {/* Sidebar Menu / Filters */}
        {/* On Mobile: We might want to limit height or collapse, but prompt says "w-full". 
            To avoid taking up entire mobile screen, we can set max-height on mobile or just let it scroll.
            For better UX, let's keep it visible but maybe compact padding. */}
        <div className="md:flex-1 overflow-y-auto p-4 md:p-6 space-y-6 md:space-y-8 max-h-[200px] md:max-h-full border-b md:border-b-0">
            <div className="grid grid-cols-1 md:block gap-4">
                <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2 md:mb-4 hidden md:block">Filtreler</h3>
                
                {/* Mobile: Filters stack compactly */}
                <div className="space-y-3 md:space-y-4">
                    <div className="space-y-1">
                        <label className="text-xs font-medium text-gray-600">Yıl</label>
                        <select className="w-full bg-gray-50 border border-gray-200 rounded-lg px-3 py-2 text-sm text-gray-700 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all"
                            value={filters.year} onChange={(e) => handleFilterChange('year', e.target.value)}>
                            <option value="All">Tüm Yıllar</option>
                            {years.map(y => <option key={y} value={y}>{y}</option>)}
                        </select>
                    </div>

                    <div className="space-y-1">
                        <label className="text-xs font-medium text-gray-600">Bölge</label>
                        <select className="w-full bg-gray-50 border border-gray-200 rounded-lg px-3 py-2 text-sm text-gray-700 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all"
                            value={filters.region} onChange={(e) => handleFilterChange('region', e.target.value)}>
                            <option value="All">Tüm Bölgeler</option>
                            {regions.map(r => <option key={r} value={r}>{r}</option>)}
                        </select>
                    </div>

                    <div className="space-y-1">
                        <label className="text-xs font-medium text-gray-600">Kategori</label>
                        <select className="w-full bg-gray-50 border border-gray-200 rounded-lg px-3 py-2 text-sm text-gray-700 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all"
                            value={filters.category} onChange={(e) => handleFilterChange('category', e.target.value)}>
                            <option value="All">Tüm Kategoriler</option>
                            {categories.map(c => <option key={c} value={c}>{c}</option>)}
                        </select>
                    </div>
                </div>
            </div>

            <div className="hidden md:block">
                 <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-4">Navigasyon</h3>
                 <ul className="space-y-2">
                     <li onClick={() => { setIsRawDataOpen(false); setIsSettingsOpen(false); }} className="flex items-center text-blue-600 font-medium cursor-pointer p-2 bg-blue-50 rounded-lg">
                         <i className="fa-solid fa-chart-pie w-6"></i> Dashboard
                     </li>
                     <li onClick={() => setIsRawDataOpen(true)} className="flex items-center text-gray-600 font-medium cursor-pointer p-2 hover:bg-gray-50 rounded-lg transition-colors">
                         <i className="fa-solid fa-table w-6"></i> Ham Veri
                     </li>
                     <li onClick={() => setIsSettingsOpen(true)} className="flex items-center text-gray-600 font-medium cursor-pointer p-2 hover:bg-gray-50 rounded-lg transition-colors">
                         <i className="fa-solid fa-gear w-6"></i> Ayarlar
                     </li>
                 </ul>
            </div>
        </div>
        
        {/* Sidebar Footer: Hidden on Mobile to save space */}
        <div className="hidden md:block p-4 border-t border-gray-100">
             <div className="flex items-center gap-3">
                 <div className="w-8 h-8 rounded-full bg-gray-200"></div>
                 <div>
                     <p className="text-sm font-semibold text-gray-700">Admin User</p>
                     <p className="text-xs text-gray-400">Pro Plan</p>
                 </div>
             </div>
        </div>
      </aside>

      {/* MAIN CONTENT */}
      <main className="flex-1 w-full h-full overflow-y-auto" ref={dashboardRef}>
        <div className="p-4 md:p-8 max-w-[1600px] mx-auto">
            {/* Header */}
            <header className="flex flex-col md:flex-row justify-between items-start md:items-center mb-6 md:mb-8 gap-4">
                <div>
                    <h2 className="text-xl md:text-2xl font-bold text-slate-800">Dashboard Genel Bakış</h2>
                    <p className="text-slate-500 text-xs md:text-sm">Finansal metrikler ve satış performans analizi.</p>
                </div>
                <div className="flex flex-wrap gap-2 md:gap-3 w-full md:w-auto">
                    {/* Mobile Navigation Buttons (Visible only on Mobile) */}
                    <button onClick={() => setIsRawDataOpen(true)} className="md:hidden flex-1 px-3 py-2 bg-white border border-gray-200 text-gray-600 rounded-lg shadow-sm text-sm font-medium">
                        <i className="fa-solid fa-table"></i> Veri
                    </button>
                    <button onClick={() => setIsSettingsOpen(true)} className="md:hidden flex-1 px-3 py-2 bg-white border border-gray-200 text-gray-600 rounded-lg shadow-sm text-sm font-medium">
                        <i className="fa-solid fa-gear"></i> Ayar
                    </button>
                    
                    <button onClick={clearData} className="flex-1 md:flex-none px-4 py-2 bg-white border border-red-200 text-red-500 rounded-lg shadow-sm hover:bg-red-50 transition-all text-sm font-medium flex items-center justify-center">
                        <i className="fa-solid fa-trash mr-2"></i> Temizle
                    </button>
                    <button id="downloadBtn" onClick={handleDownloadPDF} className="flex-1 md:flex-none px-4 py-2 bg-slate-900 text-white rounded-lg shadow-md hover:bg-slate-800 transition-all text-sm font-medium flex items-center justify-center">
                        <i className="fa-solid fa-file-pdf mr-2"></i> PDF İndir
                    </button>
                </div>
            </header>
            
            {/* AI Insights Card */}
            <InsightsCard insights={insights} />

            {/* KPI Section */}
            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 md:gap-6 mb-6 md:mb-8 animate-fade-in-up">
                <KpiCard title="Toplam Ciro" value={formatCurrency(rawKpis.totalRevenue * currentRate, currency)} icon="fa-wallet" color="text-blue-600" bg="bg-blue-50" />
                <KpiCard title="Net Kar" value={formatCurrency(rawKpis.totalProfit * currentRate, currency)} icon="fa-chart-line" color="text-emerald-600" bg="bg-emerald-50" />
                <KpiCard title="Satılan Adet" value={rawKpis.totalQuantity.toLocaleString()} icon="fa-boxes-stacked" color="text-indigo-600" bg="bg-indigo-50" />
                <KpiCard title="Kar Marjı" value={`%${rawKpis.profitMargin.toFixed(2)}`} icon="fa-percent" color="text-amber-600" bg="bg-amber-50" />
            </div>

            {/* Charts Section */}
            <div className="animate-fade-in-up" style={{ animationDelay: '0.1s' }}>
                <ChartGrid data={filteredData} currency={currency} />
            </div>
        </div>
      </main>

      {/* Chatbot (Floating) */}
      <Chatbot data={filteredData} currency={currency} />

      {/* RAW DATA MODAL */}
      {isRawDataOpen && (
          <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in-up">
              <div className="bg-white rounded-xl shadow-2xl w-full max-w-5xl flex flex-col max-h-[90vh]">
                  <div className="p-4 md:p-5 border-b border-gray-100 flex justify-between items-center">
                      <h3 className="text-lg font-bold text-slate-800">Ham Veri Tablosu</h3>
                      <button onClick={() => setIsRawDataOpen(false)} className="text-gray-400 hover:text-red-500 transition-colors">
                          <i className="fa-solid fa-xmark text-xl"></i>
                      </button>
                  </div>
                  <div className="flex-1 overflow-auto p-4 md:p-5">
                      <table className="w-full text-sm text-left text-gray-500">
                          <thead className="text-xs text-gray-700 uppercase bg-gray-50">
                              <tr>
                                  <th className="px-4 py-3 rounded-l-lg whitespace-nowrap">Tarih</th>
                                  <th className="px-4 py-3">Şehir</th>
                                  <th className="px-4 py-3 hidden md:table-cell">Kategori</th>
                                  <th className="px-4 py-3 truncate max-w-xs">Ürün</th>
                                  <th className="px-4 py-3 text-right">Ciro</th>
                                  <th className="px-4 py-3 rounded-r-lg text-right hidden md:table-cell">Kar</th>
                              </tr>
                          </thead>
                          <tbody>
                              {currentTableData.map((row, idx) => (
                                  <tr key={idx} className="bg-white border-b hover:bg-gray-50">
                                      <td className="px-4 py-3 whitespace-nowrap">{row.Siparis_Tarihi}</td>
                                      <td className="px-4 py-3 font-medium text-gray-900">{row.Sehir}</td>
                                      <td className="px-4 py-3 hidden md:table-cell">{row.Kategori}</td>
                                      <td className="px-4 py-3 truncate max-w-[100px] md:max-w-xs" title={row.Urun_Adi}>{row.Urun_Adi}</td>
                                      <td className="px-4 py-3 text-right">{formatCurrency(row.Ciro * currentRate, currency)}</td>
                                      <td className={`px-4 py-3 text-right hidden md:table-cell ${row.Kar < 0 ? 'text-red-500' : 'text-green-600'}`}>
                                          {formatCurrency(row.Kar * currentRate, currency)}
                                      </td>
                                  </tr>
                              ))}
                          </tbody>
                      </table>
                  </div>
                  <div className="p-4 border-t border-gray-100 flex justify-between items-center bg-gray-50 rounded-b-xl">
                      <span className="text-xs md:text-sm text-gray-600">
                          {currentPage} / {totalPages}
                      </span>
                      <div className="flex gap-2">
                          <button 
                              disabled={currentPage === 1}
                              onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                              className="px-2 py-1 md:px-3 bg-white border border-gray-300 rounded hover:bg-gray-100 disabled:opacity-50 text-xs md:text-sm"
                          >
                              <i className="fa-solid fa-chevron-left"></i>
                          </button>
                          <button 
                              disabled={currentPage === totalPages}
                              onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                              className="px-2 py-1 md:px-3 bg-white border border-gray-300 rounded hover:bg-gray-100 disabled:opacity-50 text-xs md:text-sm"
                          >
                              <i className="fa-solid fa-chevron-right"></i>
                          </button>
                      </div>
                  </div>
              </div>
          </div>
      )}

      {/* SETTINGS MODAL */}
      {isSettingsOpen && (
          <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in-up">
              <div className="bg-white rounded-xl shadow-2xl w-full max-w-md p-6">
                  <div className="flex justify-between items-center mb-6">
                      <h3 className="text-lg font-bold text-slate-800">Ayarlar</h3>
                      <button onClick={() => setIsSettingsOpen(false)} className="text-gray-400 hover:text-red-500">
                          <i className="fa-solid fa-xmark"></i>
                      </button>
                  </div>
                  
                  <div className="mb-6">
                      <label className="block text-sm font-medium text-gray-700 mb-2">Para Birimi</label>
                      <div className="grid grid-cols-2 gap-3">
                          {['TRY', 'USD', 'EUR', 'GBP'].map((curr) => (
                              <div 
                                  key={curr}
                                  onClick={() => setCurrency(curr)}
                                  className={`cursor-pointer p-3 border rounded-lg flex items-center justify-between ${
                                      currency === curr 
                                      ? 'border-blue-500 bg-blue-50 text-blue-700' 
                                      : 'border-gray-200 hover:border-gray-300'
                                  }`}
                              >
                                  <span className="font-bold">{curr}</span>
                                  {currency === curr && <i className="fa-solid fa-check text-blue-600"></i>}
                              </div>
                          ))}
                      </div>
                      <p className="mt-3 text-xs text-gray-500 italic bg-yellow-50 p-2 rounded border border-yellow-100">
                          <i className="fa-solid fa-circle-info mr-1 text-yellow-500"></i>
                          Not: Kur değerleri yaklaşık olarak hesaplanır (1 $ = 30 TL baz alınmıştır).
                      </p>
                  </div>

                  <button 
                      onClick={() => setIsSettingsOpen(false)}
                      className="w-full py-2.5 bg-slate-900 text-white rounded-lg font-medium hover:bg-slate-800 transition-colors"
                  >
                      Kaydet ve Kapat
                  </button>
              </div>
          </div>
      )}

    </div>
  );
};

// Insights Card Component
const InsightsCard = ({ insights }: { insights: Insight[] }) => {
  if (insights.length === 0) return null;

  return (
    <div className="bg-white p-4 md:p-6 rounded-xl shadow-sm border border-gray-100 mb-6 md:mb-8 animate-fade-in-up">
      <div className="flex items-center gap-2 mb-4">
          <div className="relative flex h-3 w-3">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
          </div>
          <h3 className="text-sm font-bold text-slate-800 uppercase tracking-wide">Yapay Zeka Analiz Raporu</h3>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {insights.map(item => (
              <div key={item.id} className="bg-gray-50 p-4 rounded-lg border border-gray-100 flex gap-3 items-start hover:shadow-sm transition-shadow">
                  <div className={`mt-1 ${item.color}`}>
                      <i className={`fa-solid ${item.icon} text-lg`}></i>
                  </div>
                  <div>
                      <h4 className="font-semibold text-gray-800 text-sm mb-1">{item.title}</h4>
                      <p className="text-xs text-gray-600 leading-relaxed">{item.text}</p>
                  </div>
              </div>
          ))}
      </div>
    </div>
  );
};

// Updated KPI Card for Light Theme
const KpiCard = ({ title, value, icon, color, bg }: { title: string, value: string, icon: string, color: string, bg: string }) => (
  <div className="bg-white p-4 md:p-6 rounded-xl shadow-sm border border-gray-100 flex items-center justify-between transition-all hover:shadow-md">
    <div>
      <p className="text-gray-500 text-xs uppercase font-bold tracking-wider mb-1">{title}</p>
      <h2 className="text-xl md:text-2xl font-bold text-slate-800 font-display">{value}</h2>
    </div>
    <div className={`w-10 h-10 md:w-12 md:h-12 rounded-lg ${bg} flex items-center justify-center text-lg md:text-xl ${color}`}>
      <i className={`fa-solid ${icon}`}></i>
    </div>
  </div>
);

export default App;