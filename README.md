# 🐜 Karınca Kolonisi (ACO) ile Uşak Arıza Ekibi Rota Optimizasyonu

| | |
|---|---|
| **Öğrenci** | Emine Nur Doğan |
| **Okul No** | 2412721052 |
| **Ders** | Yapay Zeka Sistemleri |
| **Senaryo** | Senaryo 2 (okul numarasının son hanesi: 2) |

## 📌 Problem

Bir elektrik firması **Uşak ilinde 15 farklı mahallede aynı anda arıza bildirimi** almıştır.
Tek bir teknik ekip, firmanın Uşak binasından (depo) çıkıp **tüm lokasyonları minimum sürede gezerek**
müdahale etmeli ve binaya geri dönmelidir.

Bu bir **Gezgin Satıcı Problemidir (TSP)**. 15 mahalle için 15! ≈ 1,3 trilyon olası tur olduğundan
tüm turları denemek yerine **Karınca Kolonisi Optimizasyonu (ACO)** kullanılmıştır.
Mesafeler kuş uçuşu değil, **Google Maps Distance Matrix API** ile alınan **gerçek araç yolu** mesafe ve süreleridir.

## 🖼️ Ekran Görüntüleri

**Streamlit arayüzü – en kısa rotanın harita üzerinde çizimi**
![Arayüz harita](docs/arayuz_harita.jpg)

**İterasyonlara göre en kısa mesafe grafiği ve ziyaret sırası**
![Arayüz grafik](docs/arayuz_grafik.jpg)

| Rota | Yakınsama |
|---|---|
| ![Rota](docs/rota.png) | ![Yakınsama](docs/convergence.png) |

## 📍 Lokasyonlar

**Depo:** Elektrik dağıtım şirketinin Uşak binası (Halil Kaya Gedik Bulvarı No:145, Fevzi Çakmak)

**Arıza bildirimi gelen 15 mahalle:** Kurtuluş, Ünalan, Kemalöz, Cumhuriyet, Atatürk, Fatih, Dikilitaş,
Kalfa, Bozkurt, Elmalıdere, Durak, Aybey, Işık, Karaağaç, Özdemir

Mahalleler, Google Geocoding API sonucunda gerçekten *mahalle* (`administrative_area_level_4`) olarak
dönenler arasından, şehrin dört yönüne dağılacak şekilde seçilmiştir.

## 📊 Sonuçlar

| Yöntem | Süre (dk) | Mesafe (km) |
|---|---|---|
| En yakın komşu (açgözlü) | 140,8 | 73,01 |
| **ACO (bu proje)** | **113,7** | **57,90** |
| Kesin optimum (Held-Karp, doğrulama için) | 112,8 | 56,14 |

- ACO, basit en yakın komşu yönteminden **~%19 daha iyi** rota buluyor.
- Kesin optimuma uzaklık **%0,8** (süre). 10 farklı seed ile ortalama uzaklık **%1,6**.
- Bir çalıştırma (50 karınca × 300 iterasyon) yaklaşık **1,7 saniye** sürüyor.

**ACO'nun bulduğu rota (minimum süre):**
DEPO → Kalfa → Durak → Ünalan → Kurtuluş → Özdemir → Işık → Aybey → Elmalıdere → Bozkurt →
Dikilitaş → Karaağaç → Kemalöz → Cumhuriyet → Fatih → Atatürk → DEPO
(**113,7 dk**, 59,7 km)

## 🗂️ Proje Yapısı

```
2412721052_Eminenurdogan_aco_yol_optimizasyonu/
│
├── main.py                       # Streamlit ana uygulama dosyası
├── config.py                     # ACO parametre ayarları ve dosya yolları
├── requirements.txt              # Gerekli kütüphaneler
├── 2412721052_Eminenurdogan_ACO_Rota.ipynb   # Adım adım açıklamalı notebook
├── .env.example                  # API anahtarı şablonu (gerçek .env GitHub'a gönderilmez)
├── .gitignore
│
├── data/
│   ├── coordinates.py            # Depo + 15 mahalle (adresler)
│   └── usak_mesafe_matrisi.json  # API'den alınan koordinat + mesafe/süre matrisi (önbellek)
│
├── core/
│   ├── haversine.py              # Kuş uçuşu mesafe (sadece karşılaştırma için)
│   ├── matrix_utils.py           # Google Geocoding + Distance Matrix API işlemleri
│   └── ant_algorithm.py          # Karınca Kolonisi algoritması (+ en yakın komşu, Held-Karp)
│
├── visual/
│   └── plotting.py               # Folium harita, rota ve yakınsama grafikleri
│
├── .streamlit/
│   ├── config.toml               # Streamlit tema ayarı
│   ├── secrets.toml.example      # Şablon
│   └── secrets.toml              # (gizli – .gitignore)
│
├── figure/                       # (.gitignore) çalıştırınca üretilen rota.png, convergence.png
└── docs/                         # README'deki ekran görüntüleri
```

## ⚙️ Kurulum

```bash
# 1) Repoyu klonla
git clone https://github.com/Eminenurdogan/2412721052_Eminenurdogan_aco_yol_optimizasyonu.git
cd 2412721052_Eminenurdogan_aco_yol_optimizasyonu

# 2) Sanal ortam oluştur ve kütüphaneleri kur
python -m venv .venv
.venv\Scripts\activate            # Windows   (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
```

### 🔑 Google Maps API anahtarı (isteğe bağlı)

Koordinat ve mesafe verileri `data/usak_mesafe_matrisi.json` dosyasına kaydedildiği için
**uygulama API anahtarı olmadan da çalışır.** Verileri API'den yeniden çekmek isterseniz:

1. [Google Cloud Console](https://console.cloud.google.com/) üzerinde proje oluşturun,
   **Geocoding API** ve **Distance Matrix API**'yi etkinleştirip bir API anahtarı alın.
2. `.env.example` dosyasını `.env` olarak kopyalayın ve anahtarınızı yazın:
   ```
   GOOGLE_MAPS_API_KEY="AIza..."
   ```
   veya `.streamlit/secrets.toml.example` dosyasını `.streamlit/secrets.toml` olarak kopyalayın.
3. Terminalden: `python -m core.matrix_utils --yenile`  ya da arayüzde **Veri kaynağı → Verileri API'den yenile**.

## ▶️ Kullanım

```bash
streamlit run main.py
```

Tarayıcıda açılan arayüzde:
1. Sol menüden **optimizasyon ölçütünü** (süre / mesafe) ve **ACO parametrelerini** seçin
   (karınca sayısı, iterasyon sayısı, α, β, ρ, Q, elit ağırlık, seed).
2. **🚀 Algoritmayı Başlat** butonuna basın.
3. Sonuçlar:
   - Toplam yol (km), toplam süre (dk), en yakın komşu ve kesin optimum ile karşılaştırma
   - **En kısa rotanın harita üzerinde çizimi** (numaralı duraklar, yönü gösteren hareketli çizgi)
   - **İterasyonlara göre en kısa mesafe grafiği**
   - Ziyaret sırası tablosu
   - Grafikler `figure/rota.png` ve `figure/convergence.png` olarak kaydedilir.
4. **Lokasyonlar & Matris** sekmesinde koordinatlar ve mesafe matrisi, **ACO Nasıl Çalışır?**
   sekmesinde algoritmanın açıklaması bulunur.

Notebook: `2412721052_Eminenurdogan_ACO_Rota.ipynb` dosyası tüm adımları sırayla açıklar
(veri, matris kontrolü, ACO, harita, yakınsama, parametre analizi).

## 🧠 Algoritma

Her iterasyonda:

1. **Tur oluşturma:** Her karınca depodan çıkar, gitmediği mahalleler arasından şu olasılıkla seçer
   (rulet tekerleği):

   $$P_{ij} = \frac{\tau_{ij}^{\alpha}\,\eta_{ij}^{\beta}}{\sum_{k} \tau_{ik}^{\alpha}\,\eta_{ik}^{\beta}}, \qquad \eta_{ij} = \frac{1}{d_{ij}}$$

2. **Buharlaşma:** $\tau_{ij} \leftarrow (1-\rho)\,\tau_{ij}$
3. **Feromon bırakma:** Her karınca turundaki kenarlara $Q / L_k$ ekler (kısa tur → çok feromon).
4. **Elitist takviye:** Şimdiye kadarki en iyi turun kenarlarına $e \cdot Q / L_{best}$ eklenir.

| Parametre | Varsayılan | Açıklama |
|---|---|---|
| Karınca sayısı | 50 | Her iterasyonda tur atan karınca |
| İterasyon | 300 | Döngü sayısı |
| α | 1,0 | Feromonun etkisi |
| β | 2,0 | Mesafenin (sezgisel bilginin) etkisi |
| ρ | 0,1 | Buharlaşma oranı |
| Q | 100 | Feromon sabiti |
| e | 20 | Elit ağırlık (0 = klasik Ant System) |

Varsayılanlar, notebook'taki parametre analizi ile seçilmiştir. Süre matrisi tek yönlü yollar nedeniyle
**asimetriktir**; feromon yönlü kenarlara (i→j) bırakıldığı için algoritma bunu doğal olarak destekler.

## 🔒 Gizlilik ve Güvenlik

- API anahtarı **kodda yazılı değildir**; `.env` veya `.streamlit/secrets.toml` dosyasından okunur.
- `.env`, `.streamlit/secrets.toml` ve `figure/` **`.gitignore`** içindedir ve repoya gönderilmemiştir.
- Google Cloud tarafında anahtar yalnızca Geocoding ve Distance Matrix API'leri ile sınırlandırılmıştır.
- Veriler önbelleğe alındığı için uygulama her çalıştırıldığında API'ye istek atılmaz.

## 📚 Kullanılan Teknolojiler

Python 3.13 · NumPy · Pandas · googlemaps · python-dotenv · Streamlit · Folium / streamlit-folium · Matplotlib
