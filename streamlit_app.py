import streamlit as st
import pandas as pd
import os
import altair as alt
import subprocess

# Set page config
st.set_page_config(page_title="Telefon Fiyat Analizi", layout="wide")

# Tema state başlat
if 'dark_mode' not in st.session_state:
    st.session_state['dark_mode'] = False

# Tema değişkenlerini belirle
is_dark = st.session_state['dark_mode']

# Renk paleti
if is_dark:
    bg_main  = "#0e1117"
    bg_card  = "#1c1f26"
    bg_block = "#161923"
    txt_main = "#fafafa"
    txt_sub  = "#adb5bd"
    border   = "#2d3139"
    accent   = "#4fa3e0"
else:
    bg_main  = "#ffffff"
    bg_card  = "#f0f2f6"
    bg_block = "#f8f9fa"
    txt_main = "#1a1a2e"
    txt_sub  = "#555555"
    border   = "#dee2e6"
    accent   = "#1f77b4"

# Dinamik CSS enjeksiyonu
st.markdown(f"""
    <style>
    /* ---- GENEL ARKAPLAN ---- */
    .stApp, [data-testid="stAppViewContainer"] {{
        background-color: {bg_main} !important;
        color: {txt_main} !important;
    }}
    [data-testid="stSidebar"] {{
        background-color: {bg_block} !important;
    }}
    /* ---- ANA İÇERİK BLOĞU ---- */
    [data-testid="stMainBlockContainer"] {{
        background-color: {bg_main} !important;
        padding-top: 0 !important;
    }}
    .stAppViewBlockContainer, [data-testid="stAppViewBlockContainer"] {{
        padding-top: 1rem !important;
        background-color: {bg_main} !important;
    }}
    /* ---- METİN ---- */
    h1, h2, h3, h4, h5, h6, p, label, span, div {{
        color: {txt_main} !important;
    }}
    /* ---- HEADER GİZLE ---- */
    header[data-testid="stHeader"] {{
        display: none !important;
    }}
    .stDeployButton {{ display: none !important; }}
    /* ---- ANCHOR LİNK SİMGELERİNİ GİZLE ---- */
    .st-emotion-cache-1jbcunx, a.header-anchor, a[data-testid="stHeaderLink"] {{
        display: none !important;
    }}
    [data-testid="stMarkdownContainer"] a {{
        pointer-events: none; cursor: default;
    }}
    .stMarkdown a svg {{ display: none !important; }}
    /* ---- BUTON ---- */
    .stButton > button {{
        background-color: {bg_card} !important;
        color: {txt_main} !important;
        border: 1px solid {border} !important;
        transition: all 0.2s ease;
    }}
    .stButton > button:hover {{
        border-color: {accent} !important;
        color: {accent} !important;
    }}
    /* Aktif tema butonu */
    .tema-aktif > div > button {{
        background-color: {accent} !important;
        color: #ffffff !important;
        border-color: {accent} !important;
        font-weight: bold !important;
    }}
    /* ---- TAB ---- */
    .stTabs [data-baseweb="tab-list"] {{
        background-color: {bg_main} !important;
        border-bottom: 1px solid {border} !important;
    }}
    .stTabs [data-baseweb="tab"] {{
        color: {txt_sub} !important;
    }}
    .stTabs [aria-selected="true"] {{
        color: {accent} !important;
    }}
    /* ---- DATAFRAME ---- */
    [data-testid="stDataFrame"] {{
        background-color: {bg_card} !important;
        border-radius: 8px;
        overflow: hidden;
    }}
    /* Canvas tabanlı dataframe: karanlık modda renkleri ters çevir */
    {"[data-testid='stDataFrame'] canvas { filter: invert(1) hue-rotate(180deg) !important; }" if is_dark else ""}
    /* ---- KPI KARTI ---- */
    .metric-card {{
        background-color: {bg_card};
        border-radius: 10px;
        padding: 15px;
        text-align: center;
        box-shadow: 2px 2px 6px rgba(0,0,0,0.15);
        border: 1px solid {border};
    }}
    .metric-title {{ font-size: 14px; font-weight: bold; color: {txt_sub}; }}
    .metric-value {{ font-size: 24px; font-weight: bold; color: {accent}; }}
    /* ---- SUTUN DİKEY HİZALAMA ---- */
    [data-testid="stHorizontalBlock"] {{
        align-items: center !important;
    }}
    </style>
""", unsafe_allow_html=True)

if 'toast_msg' in st.session_state:
    st.toast(st.session_state['toast_msg'], icon='🎉')
    del st.session_state['toast_msg']
if 'toast_err' in st.session_state:
    st.toast(st.session_state['toast_err'], icon='❌')
    del st.session_state['toast_err']

col1, col2 = st.columns([3, 1])
with col1:
    st.title("OOP Tabanlı Web Scraping - Telefon Fiyat Analizi", anchor=False)
    st.write("Bu dashboard, Nesne Yönelimli Programlama (OOP) teknikleriyle (Selenium & BeautifulSoup Fallback) e-ticaret sitelerinden toplanan güncel telefon fiyatlarını analiz eder.")
with col2:
    # Yan yana iki tema butonu - her zaman eşit yapıda
    t1, t2 = st.columns(2)
    with t1:
        cls = "tema-aktif" if not is_dark else "tema-pasif"
        st.markdown(f'<div class="{cls}">', unsafe_allow_html=True)
        if st.button("☀️ Açık", use_container_width=True, key="btn_light"):
            st.session_state['dark_mode'] = False
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with t2:
        cls = "tema-aktif" if is_dark else "tema-pasif"
        st.markdown(f'<div class="{cls}">', unsafe_allow_html=True)
        if st.button("🌙 Karanlık", use_container_width=True, key="btn_dark"):
            st.session_state['dark_mode'] = True
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    if st.button("Canlı Verileri Çek", use_container_width=True):
        with st.spinner("Lütfen bekleyiniz (Bu işlem bot korumasına göre 10-30sn sürebilir)..."):
            try:
                # Arka planda scraper'ı tetikliyoruz
                subprocess.run(["python", "run_scraper.py"], capture_output=True, text=True, check=True)
                st.session_state['toast_msg'] = "Canlı veriler başarıyla çekildi!"
                st.rerun()
            except subprocess.CalledProcessError as e:
                st.session_state['toast_err'] = "Veriler çekilirken bir hata oluştu!"
                st.rerun()

data = None
csv_file = "phones_data.csv"

# Otomatik CSV Okuma ve Veri Temizleme Adımları
if os.path.exists(csv_file):
    df = pd.read_csv(csv_file)
    
    # 🧹 VERİ TEMİZLEME İŞLEMLERİ:
    # 1. NaN (boş) değerleri boş string veya uygun veri türleriyle dolduruyoruz.
    df = df.fillna("")
    # 2. 'Fiyat (TL)' sütununun tam nümerik (float) olduğuna emin oluyoruz.
    df['Fiyat (TL)'] = pd.to_numeric(df['Fiyat (TL)'], errors='coerce').fillna(0)
    
    
    
    # KPI Metrikleri
    st.write("### Pazar Analizi (KPI'lar)")
    if len(df) > 0:
        avg_price = df['Fiyat (TL)'].mean()
        min_price_row = df.loc[df['Fiyat (TL)'].idxmin()]
        max_price_row = df.loc[df['Fiyat (TL)'].idxmax()]
        
        m1, m2, m3, m4 = st.columns(4)
        m1.markdown(f'<div class="metric-card"><div class="metric-title">Taranan Telefon Sayısı</div><div class="metric-value">{len(df)} Adet</div></div>', unsafe_allow_html=True)
        m2.markdown(f'<div class="metric-card"><div class="metric-title">Ortalama Piyasa Fiyatı</div><div class="metric-value">{avg_price:,.2f} TL</div></div>', unsafe_allow_html=True)
        m3.markdown(f'<div class="metric-card"><div class="metric-title">En Ucuz: {min_price_row["Marka"]} {min_price_row["Model"]}</div><div class="metric-value">{min_price_row["Fiyat (TL)"]:,.2f} TL</div></div>', unsafe_allow_html=True)
        m4.markdown(f'<div class="metric-card"><div class="metric-title">En Pahalı: {max_price_row["Marka"]} {max_price_row["Model"]}</div><div class="metric-value">{max_price_row["Fiyat (TL)"]:,.2f} TL</div></div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # GRAFİKLER BÖLÜMÜ
    st.write("### Veri Görselleştirmeleri")
    
    tab1, tab2, tab3 = st.tabs(["1. Model Fiyat Kıyaslaması", "2. Marka Fiyat Dağılımı", "3. Donanım (RAM) vs Fiyat Analizi"])
    
    chart_df = df[['Marka', 'Model', 'Fiyat (TL)', 'RAM']].copy()
    chart_df = chart_df.rename(columns={'Fiyat (TL)': 'Fiyat'})
    chart_df['Tam_Isim'] = chart_df['Marka'] + " " + chart_df['Model']
    
    # Altair grafik tema ayarı
    chart_bg    = bg_main
    chart_txt   = txt_main
    chart_grid  = border
    chart_cfg = dict(
        background=chart_bg,
        axis=alt.AxisConfig(labelColor=chart_txt, titleColor=chart_txt, gridColor=chart_grid, domainColor=chart_grid, tickColor=chart_grid),
        legend=alt.LegendConfig(labelColor=chart_txt, titleColor=chart_txt),
        title=alt.TitleConfig(color=chart_txt),
        view=alt.ViewConfig(stroke=chart_grid)
    )

    with tab1:
        st.write("#### Tüm Modellerin Fiyat Karşılaştırması (Yatay Bar Grafiği)")
        bar_chart = alt.Chart(chart_df).mark_bar().encode(
            x=alt.X('Fiyat:Q', title='Telefon Fiyatları (TL)'),
            y=alt.Y('Tam_Isim:N', title='Model İsmi', sort='-x'),
            color=alt.Color('Marka:N', legend=alt.Legend(title="Markalar")),
            tooltip=['Tam_Isim', 'Fiyat', 'RAM']
        ).properties(height=alt.Step(30)).configure(**chart_cfg)
        st.altair_chart(bar_chart, use_container_width=True)
        
    with tab2:
        st.write("#### Markalara Göre Ortalama Fiyat Dağılımı (Pie / Arc Grafiği)")
        # Marka bazında ortalama fiyat hesaplama
        brand_avg_df = chart_df.groupby('Marka')['Fiyat'].mean().reset_index()
        
        # Yüzdelik oranların hesaplanması
        total_val = brand_avg_df['Fiyat'].sum()
        brand_avg_df['Yuzde'] = (brand_avg_df['Fiyat'] / total_val) * 100
        # Pasta dilimi üstüne yazılacak metin ("Apple: %15.2" gibi)
        brand_avg_df['Etiket'] = brand_avg_df.apply(lambda row: f"{row['Marka']} (%{row['Yuzde']:.1f})", axis=1)
        
        base = alt.Chart(brand_avg_df).encode(
            theta=alt.Theta("Fiyat:Q", stack=True),
            color=alt.Color("Marka:N", legend=alt.Legend(title="Renkler", orient="right")),
            tooltip=['Marka:N', alt.Tooltip('Fiyat:Q', format=",.0f", title='Ort. Fiyat (TL)'), alt.Tooltip('Yuzde:Q', format=",.1f", title='Fiyat Payı (%)')]
        )
        
        # İçin boşluğu biraz arttırıldı ve dışa biraz daha genişletildi
        pie = base.mark_arc(innerRadius=80, outerRadius=150)
        
        # Text katmanını grafiğe giydirme
        text = base.mark_text(radius=200, size=13, fontWeight="bold").encode(
            text="Etiket:N"
        )
        
        final_chart = (pie + text).properties(height=450).configure(**chart_cfg)
        st.altair_chart(final_chart, use_container_width=True)
        
    with tab3:
        st.write("#### RAM Kapasitesine Göre Fiyat Dağılımı (Scatter Plot)")
        # RAM değerlerini sayısal olarak sıralamak için sort listesi oluştur
        scatter_df = chart_df.copy()
        scatter_df['RAM_Sayi'] = scatter_df['RAM'].str.extract(r'(\d+)').astype(float)
        ram_sirali = scatter_df.sort_values('RAM_Sayi')['RAM'].unique().tolist()
        
        # Dağılım grafiği (Scatter)
        scatter_chart = alt.Chart(scatter_df).mark_circle(size=200).encode(
            x=alt.X('RAM:O', title='RAM Kapasitesi', sort=ram_sirali),
            y=alt.Y('Fiyat:Q', title='Fiyat (TL)'),
            color='Marka:N',
            tooltip=['Tam_Isim', 'Fiyat', 'RAM']
        ).interactive().properties(height=400).configure(**chart_cfg)
        st.altair_chart(scatter_chart, use_container_width=True)

    st.markdown("---")
    st.write("### Ham Veri Tablosu (OOP Export)")
    st.dataframe(df, use_container_width=True)
    
else:
    st.warning(f"Veri bulunamadı! Lütfen önce `Canlı Verileri Çek` butonuna tıklayarak işlemi başlatın.")
    st.info("Alternatif olarak aşağıdan hazır CSV dosyanızı yükleyebilirsiniz:")
    uploaded_file = st.file_uploader("CSV yükle", type=["csv"])
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
        df = df.fillna("")
        df['Fiyat (TL)'] = pd.to_numeric(df['Fiyat (TL)'], errors='coerce').fillna(0)
        
        st.success("CSV başarıyla yüklendi!")
        st.dataframe(df)

# React Dashboard Uyumluluğu (Eski Yapıyı Bozmamak Adına Back-ward Compatibility)
# Eğer React uygulamasından fetch atılırsa diye data hazırlanıyor.
if os.path.exists(csv_file):
    mapped_data = []
    temp_df = pd.read_csv(csv_file).fillna("")
    for index, row in temp_df.iterrows():
        fiyat = float(row.get("Fiyat (TL)", 0))
        mapped_data.append({
            "Siparis_Tarihi": "2026-04-14",
            "Sehir": str(row.get("Marka", "TR")),
            "Bolge": "E-Ticaret",
            "Kategori": str(row.get("Kategori", "Elektronik")),
            "Alt_Kategori": str(row.get("Marka", "Bilinmiyor")),
            "Segment": "Bireysel",
            "Ciro": fiyat,
            "Kar": fiyat * 0.15,
            "Adet": 1,
            "Urun_Adi": str(row.get("Model", "Telefon"))
        })
    data = mapped_data
