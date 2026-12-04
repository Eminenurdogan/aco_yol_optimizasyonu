"""
matrix_utils.py - Google Maps API ile koordinat ve mesafe matrisi
-----------------------------------------------------------------
1) Geocoding API      : adres metni  ->  (enlem, boylam)
2) Distance Matrix API: her lokasyon çifti için ARAÇLA yol mesafesi (km)
                        ve süresi (dakika)

Sonuçlar data/usak_mesafe_matrisi.json dosyasına kaydedilir (önbellek).
Böylece uygulama her açıldığında API'ye tekrar istek atılmaz; hem hızlı
hem de ücretsiz kotayı harcamaz. "Verileri yenile" denirse API'ye yeniden
gidilir.

API anahtarı ASLA koda yazılmaz; .env veya .streamlit/secrets.toml
dosyasından okunur (ikisi de .gitignore içindedir).
"""

import json
import os
import time
from datetime import datetime

import googlemaps
import numpy as np
from dotenv import load_dotenv

import config
from data.coordinates import lokasyon_listesi

# Distance Matrix API tek istekte en fazla 100 eleman (origin x destination)
# ve en fazla 25 origin kabul eder. 16 hedef için 100 // 16 = 6 origin/istek.
MAKS_ELEMAN_ISTEK_BASINA = 100


# ----------------------------------------------------------------------
# API anahtarı
# ----------------------------------------------------------------------
def api_anahtari_oku():
    """
    Anahtarı önce Streamlit secrets'tan, yoksa .env dosyasından okur.
    Bulunamazsa None döner (bu durumda önbellekteki veri kullanılır).
    """
    # 1) Streamlit içinden çalışıyorsak .streamlit/secrets.toml
    try:
        import streamlit as st
        if "GOOGLE_MAPS_API_KEY" in st.secrets:
            return st.secrets["GOOGLE_MAPS_API_KEY"]
    except Exception:
        pass  # streamlit yok veya secrets.toml yok -> .env'e bak

    # 2) .env dosyası
    load_dotenv(config.PROJE_KLASORU / ".env")
    anahtar = os.getenv("GOOGLE_MAPS_API_KEY")
    if anahtar and anahtar != "BURAYA_YAPISTIR":
        return anahtar
    return None


def _tekrar_dene(fonk, *args, deneme=4, **kwargs):
    """
    Geçici API hatalarında (ağ, kota, yeni açılmış billing gecikmesi)
    isteği birkaç kez bekleyerek tekrar dener.
    """
    for i in range(deneme):
        try:
            return fonk(*args, **kwargs)
        except (googlemaps.exceptions.ApiError,
                googlemaps.exceptions.TransportError,
                googlemaps.exceptions.Timeout) as hata:
            if i == deneme - 1:
                raise
            bekle = 2 ** i
            print(f"  API hatası ({hata}); {bekle} sn sonra tekrar denenecek...")
            time.sleep(bekle)


# ----------------------------------------------------------------------
# 1) Geocoding
# ----------------------------------------------------------------------
def koordinatlari_al(istemci, lokasyonlar):
    """
    Her lokasyonun adresini Geocoding API'ye gönderir,
    lat / lng / Google'ın bulduğu tam adresi ekler.
    """
    # Güvenlik kontrolü için önce şehrin kendisini sorguluyoruz.
    # Google bir adresi tanıyamazsa hata vermez, sessizce şehrin merkez
    # noktasını döndürür. Aynı place_id gelirse o adres YANLIŞ bulunmuştur.
    sehir = _tekrar_dene(istemci.geocode, "Uşak, Türkiye", region="tr")
    sehir_place_id = sehir[0]["place_id"] if sehir else None

    sonuc = []
    for lok in lokasyonlar:
        cevap = _tekrar_dene(istemci.geocode, lok["adres"], region="tr", language=config.DIL)
        if not cevap:
            raise ValueError(f"Adres bulunamadı: {lok['adres']}")
        ilk = cevap[0]
        if ilk["place_id"] == sehir_place_id:
            raise ValueError(
                f"'{lok['adres']}' tam bulunamadı, Google sadece şehir merkezini döndürdü. "
                "Adresi daha açık yazın."
            )
        konum = ilk["geometry"]["location"]
        sonuc.append({
            "ad": lok["ad"],
            "adres": lok["adres"],
            "google_adres": ilk["formatted_address"],
            "lat": konum["lat"],
            "lng": konum["lng"],
        })
        print(f"  [OK] {lok['ad']:<40} {konum['lat']:.5f}, {konum['lng']:.5f}")
    return sonuc


# ----------------------------------------------------------------------
# 2) Distance Matrix
# ----------------------------------------------------------------------
def mesafe_matrisi_al(istemci, koordinatlar):
    """
    n x n yol mesafesi (km) ve süre (dakika) matrisi oluşturur.
    API sınırı nedeniyle origin'ler parça parça (chunk) gönderilir.
    Not: Tek yönlü yollar yüzünden A->B ile B->A farklı olabilir,
    yani matris ASİMETRİKTİR. ACO bunu doğal olarak destekler.
    """
    n = len(koordinatlar)
    noktalar = [(k["lat"], k["lng"]) for k in koordinatlar]
    mesafe = np.zeros((n, n))
    sure = np.zeros((n, n))

    parca = max(1, MAKS_ELEMAN_ISTEK_BASINA // n)  # bir istekte kaç origin
    for bas in range(0, n, parca):
        origins = noktalar[bas:bas + parca]
        cevap = _tekrar_dene(
            istemci.distance_matrix,
            origins, noktalar,
            mode=config.ULASIM_MODU, units="metric", language=config.DIL,
        )
        for i, satir in enumerate(cevap["rows"]):
            for j, eleman in enumerate(satir["elements"]):
                if eleman["status"] != "OK":
                    raise ValueError(f"{bas + i} -> {j} arası rota bulunamadı: {eleman['status']}")
                mesafe[bas + i, j] = eleman["distance"]["value"] / 1000.0  # metre -> km
                sure[bas + i, j] = eleman["duration"]["value"] / 60.0      # saniye -> dk
        print(f"  [OK] {bas}-{bas + len(origins) - 1}. satırlar alındı")

    np.fill_diagonal(mesafe, 0.0)
    np.fill_diagonal(sure, 0.0)
    return mesafe, sure


# ----------------------------------------------------------------------
# Önbellek (JSON) kaydet / yükle
# ----------------------------------------------------------------------
def kaydet(veri, dosya=config.VERI_DOSYASI):
    dosya.parent.mkdir(parents=True, exist_ok=True)
    with open(dosya, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)


def yukle(dosya=config.VERI_DOSYASI):
    with open(dosya, encoding="utf-8") as f:
        veri = json.load(f)
    veri["mesafe_km"] = np.array(veri["mesafe_km"])
    veri["sure_dk"] = np.array(veri["sure_dk"])
    return veri


def veriyi_hazirla(yenile=False, api_anahtari=None):
    """
    Ana fonksiyon. Önbellek varsa ve yenile=False ise dosyadan okur;
    yoksa Google API'den koordinat + mesafe matrisini çekip kaydeder.
    Dönen sözlük: {"lokasyonlar": [...], "mesafe_km": np.ndarray, "sure_dk": np.ndarray, ...}
    """
    if config.VERI_DOSYASI.exists() and not yenile:
        return yukle()

    anahtar = api_anahtari or api_anahtari_oku()
    if not anahtar:
        raise RuntimeError(
            "Google Maps API anahtarı bulunamadı. .env veya .streamlit/secrets.toml "
            "dosyasına GOOGLE_MAPS_API_KEY ekleyin."
        )

    istemci = googlemaps.Client(key=anahtar)
    print("1) Geocoding API ile koordinatlar alınıyor...")
    lokasyonlar = koordinatlari_al(istemci, lokasyon_listesi())
    print("2) Distance Matrix API ile yol mesafeleri alınıyor...")
    mesafe, sure = mesafe_matrisi_al(istemci, lokasyonlar)

    veri = {
        "senaryo": "Senaryo 2 - Uşak elektrik arıza ekibi (15 mahalle)",
        "olusturma_zamani": datetime.now().isoformat(timespec="seconds"),
        "ulasim_modu": config.ULASIM_MODU,
        "lokasyonlar": lokasyonlar,
        "mesafe_km": mesafe.round(3).tolist(),
        "sure_dk": sure.round(2).tolist(),
    }
    kaydet(veri)
    print(f"Kaydedildi -> {config.VERI_DOSYASI}")
    return yukle()


if __name__ == "__main__":
    # Terminalden: python -m core.matrix_utils --yenile
    import sys
    v = veriyi_hazirla(yenile="--yenile" in sys.argv)
    print(f"\n{len(v['lokasyonlar'])} lokasyon, matris boyutu {v['mesafe_km'].shape}")
