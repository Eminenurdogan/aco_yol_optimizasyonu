"""
Senaryo 2 - Uşak Elektrik Arıza Ekibi
-------------------------------------
Bir elektrik dağıtım firmasına Uşak merkezde 15 farklı mahalleden aynı anda
arıza bildirimi gelmiştir. Tek bir teknik ekip, firmanın Uşak binasından
(DEPO) çıkıp tüm mahalleleri gezecek ve tekrar binaya dönecektir.

Bu dosyada sadece lokasyonların ADLARI ve Google'a sorulacak ADRES metinleri
tutulur. Enlem/boylam değerleri burada elle YAZILMAZ; core/matrix_utils.py
içinde Google Maps Geocoding API ile alınır.

Not: Mahalleler, Google Geocoding sonucunda "administrative_area_level_4"
(mahalle) tipinde dönenler arasından, şehrin farklı yönlerine dağılacak
şekilde seçilmiştir.
"""

# Ekibin çıkış ve dönüş noktası (rotanın 0. elemanı)
DEPOT = {
    "ad": "Elektrik Dağıtım - Uşak Binası (Depo)",
    # Elektrik dağıtım şirketinin Uşak binasının açık adresi
    "adres": "Halil Kaya Gedik Bulvarı No:145, Fevzi Çakmak, Uşak Merkez, Uşak",
}

# Arıza bildirimi gelen 15 mahalle
MAHALLELER = [
    "Kurtuluş",
    "Ünalan",
    "Kemalöz",
    "Cumhuriyet",
    "Atatürk",
    "Fatih",
    "Dikilitaş",
    "Kalfa",
    "Bozkurt",
    "Elmalıdere",
    "Durak",
    "Aybey",
    "Işık",
    "Karaağaç",
    "Özdemir",
]


def lokasyon_listesi():
    """
    Depo + 15 mahalleyi tek listede döndürür.
    Her eleman: {"ad": görünen isim, "adres": Google'a gönderilecek metin}
    İndeks 0 her zaman depodur.
    """
    lokasyonlar = [DEPOT]
    for m in MAHALLELER:
        lokasyonlar.append({
            "ad": f"{m} Mah.",
            "adres": f"{m}, Uşak Merkez, Uşak, Türkiye",
        })
    return lokasyonlar


if __name__ == "__main__":
    # Hızlı kontrol: python -m data.coordinates
    for i, lok in enumerate(lokasyon_listesi()):
        print(i, lok["ad"], "->", lok["adres"])
