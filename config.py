"""
config.py - Proje genel ayarları ve ACO varsayılan parametreleri
----------------------------------------------------------------
Parametreler tek bir yerde toplandığı için kolayca değiştirilebilir.
Streamlit arayüzü bu değerleri "varsayılan" olarak kullanır; kullanıcı
kenar çubuğundan (sidebar) hepsini değiştirebilir.
"""

from pathlib import Path

# ----------------------------------------------------------------------
# Klasör / dosya yolları
# ----------------------------------------------------------------------
PROJE_KLASORU = Path(__file__).resolve().parent
VERI_DOSYASI = PROJE_KLASORU / "data" / "usak_mesafe_matrisi.json"  # API sonuç önbelleği
FIGURE_KLASORU = PROJE_KLASORU / "figure"                          # kaydedilen grafikler

# ----------------------------------------------------------------------
# ACO (Karınca Kolonisi) varsayılan parametreleri
# ----------------------------------------------------------------------
# Bu değerler, 16 noktalı Uşak verisinde parametre taraması yapılarak seçildi
# (bkz. notebook "Parametre analizi" bölümü). Kesin optimuma ortalama ~%1-2 yakınlık.
ACO_VARSAYILAN = {
    "karinca_sayisi": 50,     # her iterasyonda tur atan karınca sayısı
    "iterasyon_sayisi": 300,  # algoritmanın kaç tur döneceği
    "alpha": 1.0,             # α: feromonun (geçmiş tecrübe) etkisi
    "beta": 2.0,              # β: sezgisel bilginin (1/mesafe) etkisi
    "buharlasma": 0.1,        # ρ: her iterasyonda feromonun buharlaşma oranı (0-1)
    "Q": 100.0,               # bırakılan feromon miktarı sabiti
    "elit_agirlik": 20.0,     # e: en iyi tura ekstra feromon (0 = klasik Ant System)
    "seed": 42,               # tekrar üretilebilir sonuç için rastgelelik tohumu
}

# Optimizasyon ölçütü: "mesafe" (km) veya "sure" (dakika)
# Senaryo "minimum sürede" dediği için arayüzde ikisi de seçilebilir.
VARSAYILAN_OLCUT = "sure"

# Google Distance Matrix ayarları
ULASIM_MODU = "driving"   # araçla yol mesafesi (kuş uçuşu DEĞİL)
DIL = "tr"
