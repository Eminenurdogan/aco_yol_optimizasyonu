"""
haversine.py - Kuş uçuşu (büyük çember) mesafe hesabı
------------------------------------------------------
Derste yapılan uygulamada mesafeler bu formülle hesaplanıyordu.
Bu ödevde ASIL mesafe Google Distance Matrix API'den gelen gerçek yol
mesafesidir; bu dosya yalnızca KARŞILAŞTIRMA amacıyla tutulur
(yol mesafesi / kuş uçuşu oranını göstermek için).
"""

import math

DUNYA_YARICAPI_KM = 6371.0


def haversine_km(lat1, lon1, lat2, lon2):
    """İki koordinat arasındaki kuş uçuşu mesafeyi km cinsinden döndürür."""
    # dereceyi radyana çevir
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return DUNYA_YARICAPI_KM * c


def haversine_matrisi(koordinatlar):
    """[(lat, lng), ...] listesinden n x n kuş uçuşu mesafe matrisi üretir."""
    n = len(koordinatlar)
    return [[haversine_km(*koordinatlar[i], *koordinatlar[j]) for j in range(n)] for i in range(n)]
