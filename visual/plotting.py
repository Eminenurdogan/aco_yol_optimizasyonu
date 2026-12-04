"""
plotting.py - Rota haritası ve yakınsama (convergence) grafikleri
-----------------------------------------------------------------
* rota_haritasi()     : Folium ile interaktif harita (Streamlit'te gösterilir)
* rota_grafigi()      : Matplotlib ile statik rota çizimi  -> figure/rota.png
* yakinsama_grafigi() : İterasyonlara göre en kısa mesafe  -> figure/convergence.png
"""

import folium
import matplotlib

matplotlib.use("Agg")  # ekran olmadan (Streamlit / sunucu) çizim yapabilmek için
import matplotlib.pyplot as plt
from folium.plugins import AntPath

import config

DEPO_RENK = "#d62728"   # kırmızı
MAH_RENK = "#1f77b4"    # mavi
ROTA_RENK = "#2ca02c"   # yeşil


# ----------------------------------------------------------------------
# 1) İnteraktif harita (Folium)
# ----------------------------------------------------------------------
def rota_haritasi(lokasyonlar, tur=None, mesafe=None, sure=None):
    """
    lokasyonlar : [{"ad", "lat", "lng", ...}, ...]   (0. eleman depo)
    tur         : [0, 5, 3, ..., 0] ziyaret sırası (None ise sadece noktalar)
    mesafe/sure : n x n matrisler; verilirse her durağın açılır penceresinde
                  bir önceki duraktan gelen mesafe/süre gösterilir.
    """
    ort_lat = sum(l["lat"] for l in lokasyonlar) / len(lokasyonlar)
    ort_lng = sum(l["lng"] for l in lokasyonlar) / len(lokasyonlar)
    harita = folium.Map(location=[ort_lat, ort_lng], zoom_start=13, tiles="OpenStreetMap")

    # Ziyaret sırası: düğüm -> kaçıncı durak
    sira = {dugum: k for k, dugum in enumerate(tur[:-1])} if tur else {}

    for i, lok in enumerate(lokasyonlar):
        if i == 0:
            folium.Marker(
                [lok["lat"], lok["lng"]],
                tooltip=f"🏢 {lok['ad']}",
                popup=folium.Popup(f"<b>{lok['ad']}</b><br>Başlangıç ve bitiş noktası", max_width=250),
                icon=folium.Icon(color="red", icon="home", prefix="fa"),
            ).add_to(harita)
            continue

        etiket = str(sira[i]) if i in sira else "•"
        bilgi = f"<b>{sira.get(i, '-')}. durak: {lok['ad']}</b><br>{lok.get('google_adres', '')}"
        if tur and mesafe is not None and i in sira:
            onceki = tur[sira[i] - 1]
            bilgi += (f"<br>Önceki duraktan: {mesafe[onceki][i]:.2f} km"
                      + (f", {sure[onceki][i]:.1f} dk" if sure is not None else ""))
        # Numaralı yuvarlak işaret (ziyaret sırası)
        folium.Marker(
            [lok["lat"], lok["lng"]],
            tooltip=f"{etiket}. {lok['ad']}",
            popup=folium.Popup(bilgi, max_width=280),
            icon=folium.DivIcon(html=(
                f'<div style="background:{MAH_RENK};color:white;border:2px solid white;'
                f'border-radius:50%;width:26px;height:26px;line-height:22px;text-align:center;'
                f'font-weight:bold;font-size:12px;box-shadow:0 0 3px #333;'
                f'transform:translate(-13px,-13px)">{etiket}</div>'
            )),
        ).add_to(harita)

    if tur:
        noktalar = [[lokasyonlar[d]["lat"], lokasyonlar[d]["lng"]] for d in tur]
        # AntPath: hareket eden kesikli çizgi -> rotanın YÖNÜNÜ gösterir
        AntPath(noktalar, color=ROTA_RENK, weight=5, opacity=0.85, delay=800,
                tooltip="ACO en kısa rota (duraklar arası düz çizgi)").add_to(harita)

    harita.fit_bounds([[l["lat"], l["lng"]] for l in lokasyonlar], padding=(20, 20))
    return harita


# ----------------------------------------------------------------------
# 2) Statik rota çizimi (rapor / README için PNG)
# ----------------------------------------------------------------------
def rota_grafigi(lokasyonlar, tur, toplam, birim, baslik_ek=""):
    fig, ax = plt.subplots(figsize=(9, 7.5))
    xs = [lokasyonlar[d]["lng"] for d in tur]
    ys = [lokasyonlar[d]["lat"] for d in tur]

    # Rota çizgileri + yön okları
    for k in range(len(tur) - 1):
        ax.annotate("", xy=(xs[k + 1], ys[k + 1]), xytext=(xs[k], ys[k]),
                    arrowprops=dict(arrowstyle="-|>", color=ROTA_RENK, lw=2, shrinkA=8, shrinkB=8))

    for k, d in enumerate(tur[:-1]):
        lok = lokasyonlar[d]
        if d == 0:
            ax.scatter(lok["lng"], lok["lat"], s=260, c=DEPO_RENK, marker="s", zorder=3, edgecolor="k")
            ax.annotate("DEPO", (lok["lng"], lok["lat"]), xytext=(8, -14), textcoords="offset points",
                        fontsize=9, fontweight="bold", color=DEPO_RENK)
        else:
            ax.scatter(lok["lng"], lok["lat"], s=220, c=MAH_RENK, zorder=3, edgecolor="white")
            ax.annotate(str(k), (lok["lng"], lok["lat"]), ha="center", va="center",
                        fontsize=8, color="white", fontweight="bold", zorder=4)
            ax.annotate(lok["ad"].replace(" Mah.", ""), (lok["lng"], lok["lat"]),
                        xytext=(9, 5), textcoords="offset points", fontsize=8)

    ax.set_title(f"Uşak Arıza Ekibi - ACO En Kısa Rota{baslik_ek}\nToplam: {toplam:.2f} {birim}",
                 fontsize=12)
    ax.set_xlabel("Boylam")
    ax.set_ylabel("Enlem")
    ax.grid(alpha=0.3)
    ax.set_aspect(1 / 0.78)  # ~38.7° enlemde 1° boylam ≈ 0.78° enlem uzunluğu
    fig.tight_layout()
    return fig


# ----------------------------------------------------------------------
# 3) Yakınsama grafiği: iterasyonlara göre en kısa mesafe
# ----------------------------------------------------------------------
def yakinsama_grafigi(gecmis, birim, optimum=None, en_yakin_komsu=None):
    fig, ax = plt.subplots(figsize=(9, 4.8))
    iterasyonlar = range(1, len(gecmis["en_iyi"]) + 1)

    ax.plot(iterasyonlar, gecmis["ortalama"], color="#bbbbbb", lw=1, label="Karıncaların ortalaması")
    ax.plot(iterasyonlar, gecmis["iterasyon_en_iyi"], color="#ff7f0e", lw=1, alpha=0.7,
            label="İterasyonun en iyisi")
    ax.plot(iterasyonlar, gecmis["en_iyi"], color=ROTA_RENK, lw=2.5, label="Şimdiye kadarki en iyi")

    if en_yakin_komsu is not None:
        ax.axhline(en_yakin_komsu, color="#9467bd", ls=":", lw=1.5,
                   label=f"En yakın komşu ({en_yakin_komsu:.2f})")
    if optimum is not None:
        ax.axhline(optimum, color="k", ls="--", lw=1.2, label=f"Kesin optimum ({optimum:.2f})")

    ax.set_title("İterasyonlara Göre En Kısa Tur Değişimi (Yakınsama)")
    ax.set_xlabel("İterasyon")
    ax.set_ylabel(f"Tur uzunluğu ({birim})")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    return fig


def figur_kaydet(fig, dosya_adi):
    """Grafiği figure/ klasörüne kaydeder ve yolunu döndürür."""
    config.FIGURE_KLASORU.mkdir(exist_ok=True)
    yol = config.FIGURE_KLASORU / dosya_adi
    fig.savefig(yol, dpi=150, bbox_inches="tight")
    return yol
