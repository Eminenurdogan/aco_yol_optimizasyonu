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
ACO_VARSAYILAN = {
    "karinca_sayisi": 30,     # her iterasyonda tur atan karınca sayısı
    "iterasyon_sayisi": 150,  # algoritmanın kaç tur döneceği
    "alpha": 1.0,             # α: feromonun (geçmiş tecrübe) etkisi
    "beta": 3.0,              # β: sezgisel bilginin (1/mesafe) etkisi
    "buharlasma": 0.5,        # ρ: her iterasyonda feromonun buharlaşma oranı (0-1)
    "Q": 100.0,               # bırakılan feromon miktarı sabiti
    "seed": 42,               # tekrar üretilebilir sonuç için rastgelelik tohumu
}

# Optimizasyon ölçütü: "mesafe" (km) veya "sure" (dakika)
# Senaryo "minimum sürede" dediği için arayüzde ikisi de seçilebilir.
VARSAYILAN_OLCUT = "sure"

# Google Distance Matrix ayarları
ULASIM_MODU = "driving"   # araçla yol mesafesi (kuş uçuşu DEĞİL)
DIL = "tr"
