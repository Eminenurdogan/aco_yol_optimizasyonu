"""
main.py - Streamlit arayüzü
---------------------------
Senaryo 2: Uşak'ta 15 mahalleden aynı anda arıza bildirimi alan elektrik
firmasının teknik ekibi için Karınca Kolonisi (ACO) ile en kısa rota.

Çalıştırma:  streamlit run main.py
"""

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import config
from core.ant_algorithm import KarincaKolonisi, en_yakin_komsu, kesin_optimum
from core.matrix_utils import api_anahtari_oku, veriyi_hazirla
from visual.plotting import figur_kaydet, rota_grafigi, rota_haritasi, yakinsama_grafigi

st.set_page_config(page_title="ACO - Uşak Arıza Rotası", page_icon="🐜", layout="wide")


# ----------------------------------------------------------------------
# Veri yükleme (önbellekten; API'ye sadece kullanıcı isterse gidilir)
# ----------------------------------------------------------------------
@st.cache_data(show_spinner="Veriler yükleniyor...")
def veri_yukle(yenile=False):
    return veriyi_hazirla(yenile=yenile)


@st.cache_data(show_spinner=False)
def optimum_hesapla(olcut):
    v = veri_yukle()
    M = v["mesafe_km"] if olcut == "mesafe" else v["sure_dk"]
    return kesin_optimum(M)


try:
    veri = veri_yukle()
except Exception as hata:
    st.error(f"Veri yüklenemedi: {hata}")
    st.stop()

lokasyonlar = veri["lokasyonlar"]
MESAFE, SURE = veri["mesafe_km"], veri["sure_dk"]

# ----------------------------------------------------------------------
# Başlık
# ----------------------------------------------------------------------
st.title("🐜 Karınca Kolonisi ile Arıza Ekibi Rota Optimizasyonu")
st.markdown(
    "**Senaryo 2 – Uşak:** Elektrik firmasına 15 farklı mahalleden aynı anda arıza bildirimi geldi. "
    "Tek teknik ekip, firmanın Uşak binasından çıkıp **tüm mahalleleri bir kez gezip** geri dönecek. "
    "Mesafe ve süreler **Google Maps Distance Matrix API** ile alınan gerçek araç yolu değerleridir."
)

# ----------------------------------------------------------------------
# Kenar çubuğu: kullanıcı parametreleri
# ----------------------------------------------------------------------
V = config.ACO_VARSAYILAN
with st.sidebar:
    st.header("⚙️ ACO Parametreleri")
    olcut = st.radio(
        "Optimizasyon ölçütü",
        ["sure", "mesafe"],
        index=0 if config.VARSAYILAN_OLCUT == "sure" else 1,
        format_func=lambda x: "⏱️ Süre (dakika)" if x == "sure" else "📏 Mesafe (km)",
        help="Senaryo 'minimum sürede' dediği için varsayılan süredir.",
    )
    karinca = st.slider("🐜 Karınca sayısı", 5, 150, V["karinca_sayisi"], 5)
    iterasyon = st.slider("🔁 İterasyon sayısı", 10, 1000, V["iterasyon_sayisi"], 10)
    alpha = st.slider("α (alpha) – feromon etkisi", 0.0, 5.0, V["alpha"], 0.1)
    beta = st.slider("β (beta) – mesafe etkisi", 0.0, 10.0, V["beta"], 0.5)
    rho = st.slider("ρ (rho) – buharlaşma oranı", 0.01, 0.99, V["buharlasma"], 0.01)
    Q = st.number_input("Q – feromon sabiti", 1.0, 10000.0, V["Q"], 10.0)
    elit = st.slider("e – elit ağırlık (0 = klasik AS)", 0.0, 50.0, V["elit_agirlik"], 1.0)
    seed_kullan = st.checkbox("Sabit seed (tekrarlanabilir sonuç)", value=True)
    seed = st.number_input("Seed", 0, 10_000, V["seed"]) if seed_kullan else None

    calistir = st.button("🚀 Algoritmayı Başlat", type="primary", use_container_width=True)

    with st.expander("🗂️ Veri kaynağı"):
        st.caption(f"Önbellek: `data/{config.VERI_DOSYASI.name}`")
        st.caption(f"Oluşturma: {veri.get('olusturma_zamani', '-')}")
        if api_anahtari_oku():
            st.warning("Yenileme Google Maps API'ye istek atar (ücretli kotadan düşer).")
            if st.button("Verileri API'den yenile"):
                veri_yukle.clear()
                optimum_hesapla.clear()
                veri_yukle(yenile=True)
                st.rerun()
        else:
            st.caption("API anahtarı yok; kayıtlı veri kullanılıyor.")

MATRIS = SURE if olcut == "sure" else MESAFE
BIRIM = "dk" if olcut == "sure" else "km"

# ----------------------------------------------------------------------
# Sekmeler
# ----------------------------------------------------------------------
sekme_sonuc, sekme_veri, sekme_hakkinda = st.tabs(["📍 Rota Sonucu", "📊 Lokasyonlar & Matris", "ℹ️ ACO Nasıl Çalışır?"])

# ---------------------------- SONUÇ ----------------------------------
with sekme_sonuc:
    if calistir:
        cubuk = st.progress(0.0, text="Karıncalar yola çıktı...")

        def ilerleme(it, toplam, en_iyi):
            if it % max(1, toplam // 50) == 0 or it == toplam:
                cubuk.progress(it / toplam, text=f"İterasyon {it}/{toplam} – en iyi: {en_iyi:.2f} {BIRIM}")

        aco = KarincaKolonisi(MATRIS, karinca_sayisi=karinca, iterasyon_sayisi=iterasyon,
                              alpha=alpha, beta=beta, buharlasma=rho, Q=Q,
                              elit_agirlik=elit, seed=seed)
        tur, maliyet, gecmis = aco.calistir(ilerleme)
        cubuk.empty()
        st.session_state["sonuc"] = {
            "tur": tur, "maliyet": maliyet, "gecmis": gecmis, "olcut": olcut,
            "parametre": dict(karinca=karinca, iterasyon=iterasyon, alpha=alpha, beta=beta,
                              rho=rho, Q=Q, elit=elit, seed=seed),
        }

    sonuc = st.session_state.get("sonuc")
    if not sonuc or sonuc["olcut"] != olcut:
        st.info("👈 Parametreleri seçip **Algoritmayı Başlat** butonuna basın.")
        st.subheader("Arıza bildirimi gelen lokasyonlar")
        st_folium(rota_haritasi(lokasyonlar), height=500, use_container_width=True, returned_objects=[])
    else:
        tur, maliyet, gecmis = sonuc["tur"], sonuc["maliyet"], sonuc["gecmis"]
        toplam_km = sum(MESAFE[tur[k], tur[k + 1]] for k in range(len(tur) - 1))
        toplam_dk = sum(SURE[tur[k], tur[k + 1]] for k in range(len(tur) - 1))
        nn_maliyet = en_yakin_komsu(MATRIS)[1]
        optimum = optimum_hesapla(olcut)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📏 Toplam yol", f"{toplam_km:.2f} km")
        c2.metric("⏱️ Toplam sürüş süresi", f"{toplam_dk:.1f} dk")
        c3.metric("En yakın komşuya göre", f"%{100 * (1 - maliyet / nn_maliyet):.1f} daha iyi",
                  help=f"Açgözlü en yakın komşu yöntemi: {nn_maliyet:.2f} {BIRIM}")
        c4.metric("Kesin optimuma uzaklık", f"%{100 * (maliyet / optimum - 1):.2f}",
                  help=f"Held-Karp ile hesaplanan kesin optimum: {optimum:.2f} {BIRIM}")

        st.subheader("🗺️ En kısa rotanın harita üzerinde çizimi")
        st_folium(rota_haritasi(lokasyonlar, tur, MESAFE, SURE), height=520,
                  use_container_width=True, returned_objects=[])
        st.caption("Numaralar ziyaret sırasını, hareketli yeşil çizgi rotanın yönünü gösterir. "
                   "Çizgiler duraklar arası düz bağlantıdır; hesapta gerçek yol mesafesi kullanılmıştır.")

        sol, sag = st.columns([3, 2])
        with sol:
            st.subheader("📉 İterasyonlara göre en kısa mesafe")
            fig_y = yakinsama_grafigi(gecmis, BIRIM, optimum, nn_maliyet)
            st.pyplot(fig_y)
        with sag:
            st.subheader("📋 Ziyaret sırası")
            satirlar = []
            for k in range(len(tur) - 1):
                a, b = tur[k], tur[k + 1]
                satirlar.append({"Sıra": k + 1, "Nereden": lokasyonlar[a]["ad"], "Nereye": lokasyonlar[b]["ad"],
                                 "km": round(MESAFE[a, b], 2), "dk": round(SURE[a, b], 1)})
            st.dataframe(pd.DataFrame(satirlar), hide_index=True, use_container_width=True, height=420)

        # Grafikleri figure/ klasörüne kaydet (rota.png, convergence.png)
        fig_r = rota_grafigi(lokasyonlar, tur, maliyet, BIRIM)
        figur_kaydet(fig_r, "rota.png")
        figur_kaydet(fig_y, "convergence.png")
        with st.expander("Statik rota grafiği (figure/rota.png)"):
            st.pyplot(fig_r)

# ---------------------------- VERİ -----------------------------------
with sekme_veri:
    st.subheader("Lokasyonlar (Google Geocoding API)")
    st.dataframe(
        pd.DataFrame([{"#": i, "Ad": l["ad"], "Google adresi": l["google_adres"],
                       "Enlem": round(l["lat"], 5), "Boylam": round(l["lng"], 5)}
                      for i, l in enumerate(lokasyonlar)]),
        hide_index=True, use_container_width=True,
    )
    st.subheader(f"Mesafe matrisi ({'süre, dk' if olcut == 'sure' else 'yol mesafesi, km'})")
    kisa = [l["ad"].replace(" Mah.", "").replace("Elektrik Dağıtım - Uşak Binası (Depo)", "DEPO")
            for l in lokasyonlar]
    st.dataframe(pd.DataFrame(MATRIS, index=kisa, columns=kisa).round(2), use_container_width=True)
    st.caption("Satır = nereden, sütun = nereye. Tek yönlü yollar nedeniyle matris asimetriktir.")

# ---------------------------- HAKKINDA -------------------------------
with sekme_hakkinda:
    st.markdown(r"""
**Karınca Kolonisi Optimizasyonu (ACO)**, karıncaların yiyecek ararken yola bıraktıkları
feromon izinden esinlenir. Kısa yolu kullanan karıncalar daha sık gidip geldiği için o yolda
feromon birikir; diğer karıncalar da feromonu yoğun yolları tercih eder.

1. **Tur oluşturma** – her karınca depodan çıkar, gitmediği mahalleler arasından olasılıkla seçer:
   $P_{ij} = \dfrac{\tau_{ij}^{\alpha}\,\eta_{ij}^{\beta}}{\sum_k \tau_{ik}^{\alpha}\,\eta_{ik}^{\beta}}, \quad \eta_{ij} = 1/d_{ij}$
2. **Buharlaşma** – $\tau_{ij} \leftarrow (1-\rho)\,\tau_{ij}$
3. **Feromon bırakma** – her karınca turundaki kenarlara $Q / L_k$ ekler.
4. **Elitist takviye** – en iyi turun kenarlarına ayrıca $e \cdot Q / L_{best}$ eklenir.

| Parametre | Etkisi |
|---|---|
| α | Büyürse karıncalar feromonu (kolektif tecrübeyi) daha çok izler |
| β | Büyürse yakın mahalleyi seçme eğilimi artar (açgözlü davranış) |
| ρ | Büyürse eski bilgi hızlı unutulur, keşif artar |
| e | Büyürse arama bulunan en iyi rotanın çevresinde yoğunlaşır |
""")
