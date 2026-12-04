"""
ant_algorithm.py - Karınca Kolonisi Optimizasyonu (Ant Colony Optimization)
---------------------------------------------------------------------------
Problem: Gezgin Satıcı Problemi (TSP). Arıza ekibi depodan (0. düğüm) çıkar,
15 mahallenin her birine TAM BİR KEZ uğrar ve depoya geri döner. Amaç toplam
maliyeti (mesafe km veya süre dk) en aza indirmektir.

Fikir (gerçek karıncalardan):
  * Karıncalar yuvadan yiyeceğe giderken yola FEROMON bırakır.
  * Kısa yolu kullanan karınca daha çabuk döner, o yol daha çok feromon toplar.
  * Diğer karıncalar feromonu yoğun yolları daha yüksek olasılıkla seçer.
  * Feromon zamanla BUHARLAŞIR; böylece kötü yollar unutulur.

Kullanılan formüller (Ant System, Dorigo 1996):

  1) i düğümündeki karıncanın, henüz gitmediği j düğümünü seçme olasılığı:

                 [τ_ij]^α · [η_ij]^β
       P_ij = ─────────────────────────      η_ij = 1 / d_ij  (sezgisel bilgi)
               Σ_k [τ_ik]^α · [η_ik]^β       (k: gidilmemiş düğümler)

  2) Buharlaşma:        τ_ij ← (1 - ρ) · τ_ij
  3) Feromon bırakma:   τ_ij ← τ_ij + Σ_karınca  Q / L_karınca
                        (sadece karıncanın turunda kullandığı i→j kenarına)
  4) Elitist takviye (isteğe bağlı, Elitist Ant System):
                        τ_ij ← τ_ij + e · Q / L_en_iyi
                        (şimdiye kadarki EN İYİ turun kenarlarına ekstra feromon;
                         e = elit ağırlık, 0 verilirse klasik Ant System olur)

Parametreler:
  α (alpha)  : feromonun önemi. Büyükse karıncalar "kalabalığı" izler.
  β (beta)   : mesafenin önemi. Büyükse karıncalar açgözlü (en yakına git) davranır.
  ρ (rho)    : buharlaşma oranı. Büyükse eski bilgi hızlı unutulur.
  Q          : bırakılan feromon miktarı sabiti.
  e (elit)   : en iyi tura verilen ekstra feromon ağırlığı (0 = kapalı).
  karınca sayısı, iterasyon sayısı.

Not: Matris asimetrik olabilir (tek yönlü yollar). Feromon i→j yönlü
kenara bırakıldığı için algoritma bunu doğal olarak destekler.
"""

import numpy as np


class KarincaKolonisi:
    def __init__(self, maliyet_matrisi, karinca_sayisi=30, iterasyon_sayisi=150,
                 alpha=1.0, beta=3.0, buharlasma=0.5, Q=100.0, elit_agirlik=0.0, baslangic=0, seed=None):
        # --- Girdi kontrolleri ---
        self.d = np.asarray(maliyet_matrisi, dtype=float)
        if self.d.ndim != 2 or self.d.shape[0] != self.d.shape[1]:
            raise ValueError("Maliyet matrisi kare (n x n) olmalıdır.")
        if not 0 < buharlasma < 1:
            raise ValueError("Buharlaşma oranı 0 ile 1 arasında olmalıdır.")
        if karinca_sayisi < 1 or iterasyon_sayisi < 1:
            raise ValueError("Karınca ve iterasyon sayısı en az 1 olmalıdır.")
        if elit_agirlik < 0:
            raise ValueError("Elit ağırlık negatif olamaz.")

        self.n = self.d.shape[0]
        self.m = int(karinca_sayisi)
        self.iterasyon = int(iterasyon_sayisi)
        self.alpha = float(alpha)
        self.beta = float(beta)
        self.rho = float(buharlasma)
        self.Q = float(Q)
        self.elit = float(elit_agirlik)
        self.baslangic = baslangic
        self.rng = np.random.default_rng(seed)

        # --- Sezgisel bilgi η = 1 / d ---
        # Köşegen (i -> i) 0 olduğu için sıfıra bölmeyi engelliyoruz.
        with np.errstate(divide="ignore"):
            self.eta = np.where(self.d > 0, 1.0 / self.d, 0.0)

        # --- Başlangıç feromonu ---
        # Yaygın yaklaşım: τ0 = 1 / (n · ortalama kenar maliyeti).
        # Tüm kenarlar eşit feromonla başlar, yani başta hiçbir yol ayrıcalıklı değildir.
        ortalama = self.d[self.d > 0].mean()
        self.tau0 = 1.0 / (self.n * ortalama)
        self.tau = np.full((self.n, self.n), self.tau0)

    # ------------------------------------------------------------------
    def tur_maliyeti(self, tur):
        """Turun toplam maliyeti (son düğümden başlangıca dönüş dahil)."""
        return sum(self.d[tur[k], tur[k + 1]] for k in range(len(tur) - 1))

    # ------------------------------------------------------------------
    def _bir_karinca_turu(self):
        """
        Tek bir karıncanın turu oluşturması.
        Başlangıç düğümünden çıkar, her adımda P_ij olasılığına göre
        (rulet tekerleği seçimi) bir sonraki düğümü seçer.
        """
        tur = [self.baslangic]
        ziyaret_edilmedi = np.ones(self.n, dtype=bool)
        ziyaret_edilmedi[self.baslangic] = False

        # Olasılık formülünün pay kısmı her kenar için bir kez hesaplanır
        cekicilik = (self.tau ** self.alpha) * (self.eta ** self.beta)

        mevcut = self.baslangic
        for _ in range(self.n - 1):
            pay = cekicilik[mevcut] * ziyaret_edilmedi  # gidilmiş düğümler 0 olur
            toplam = pay.sum()
            if toplam == 0:  # sayısal taşma olursa eşit olasılıkla seç
                olasilik = ziyaret_edilmedi / ziyaret_edilmedi.sum()
            else:
                olasilik = pay / toplam
            sonraki = self.rng.choice(self.n, p=olasilik)  # rulet tekerleği
            tur.append(int(sonraki))
            ziyaret_edilmedi[sonraki] = False
            mevcut = sonraki

        tur.append(self.baslangic)  # depoya geri dönüş
        return tur

    # ------------------------------------------------------------------
    def _feromon_guncelle(self, turlar, maliyetler, en_iyi_tur=None, en_iyi_maliyet=None):
        """Önce buharlaşma, sonra her karıncanın kendi turuna feromon bırakması."""
        # 2) Buharlaşma: tüm kenarlardaki feromon (1 - ρ) oranında azalır
        self.tau *= (1.0 - self.rho)

        # 3) Bırakma: kısa tur (küçük L) daha çok feromon bırakır (Q / L)
        for tur, L in zip(turlar, maliyetler):
            miktar = self.Q / L
            for k in range(len(tur) - 1):
                i, j = tur[k], tur[k + 1]
                self.tau[i, j] += miktar

        # 4) Elitist takviye: en iyi turun kenarları ekstra güçlendirilir.
        #    Böylece koloni bulunan en iyi çözümün etrafında daha yoğun arar.
        if self.elit > 0 and en_iyi_tur is not None:
            miktar = self.elit * self.Q / en_iyi_maliyet
            for k in range(len(en_iyi_tur) - 1):
                self.tau[en_iyi_tur[k], en_iyi_tur[k + 1]] += miktar

    # ------------------------------------------------------------------
    def calistir(self, ilerleme_fonksiyonu=None):
        """
        Algoritmanın ana döngüsü.
        Dönüş: (en_iyi_tur, en_iyi_maliyet, gecmis)
          gecmis = {"en_iyi": [...], "iterasyon_en_iyi": [...], "ortalama": [...]}
          her liste iterasyon başına bir değer içerir (grafik için).
        """
        en_iyi_tur, en_iyi_maliyet = None, np.inf
        gecmis = {"en_iyi": [], "iterasyon_en_iyi": [], "ortalama": []}

        for it in range(self.iterasyon):
            # 1) Her karınca bağımsız olarak bir tur oluşturur
            turlar = [self._bir_karinca_turu() for _ in range(self.m)]
            maliyetler = [self.tur_maliyeti(t) for t in turlar]

            # Bu iterasyonun en iyisi ve şimdiye kadarki en iyi güncellenir
            idx = int(np.argmin(maliyetler))
            if maliyetler[idx] < en_iyi_maliyet:
                en_iyi_maliyet = maliyetler[idx]
                en_iyi_tur = turlar[idx]

            # 2-3-4) Feromon güncelleme
            self._feromon_guncelle(turlar, maliyetler, en_iyi_tur, en_iyi_maliyet)

            # Grafik için kayıt
            gecmis["en_iyi"].append(en_iyi_maliyet)
            gecmis["iterasyon_en_iyi"].append(maliyetler[idx])
            gecmis["ortalama"].append(float(np.mean(maliyetler)))

            if ilerleme_fonksiyonu:  # Streamlit ilerleme çubuğu için
                ilerleme_fonksiyonu(it + 1, self.iterasyon, en_iyi_maliyet)

        return en_iyi_tur, float(en_iyi_maliyet), gecmis


# ----------------------------------------------------------------------
# Karşılaştırma için basit yöntem: En Yakın Komşu (Nearest Neighbor)
# ----------------------------------------------------------------------
def en_yakin_komsu(maliyet_matrisi, baslangic=0):
    """
    Açgözlü yöntem: her adımda gidilmemiş en yakın düğüme git.
    ACO'nun bu basit yöntemden daha iyi sonuç verdiğini göstermek için kullanılır.
    """
    d = np.asarray(maliyet_matrisi)
    n = len(d)
    tur, kalan = [baslangic], set(range(n)) - {baslangic}
    while kalan:
        son = tur[-1]
        sonraki = min(kalan, key=lambda j: d[son, j])
        tur.append(sonraki)
        kalan.remove(sonraki)
    tur.append(baslangic)
    maliyet = sum(d[tur[k], tur[k + 1]] for k in range(n))
    return tur, float(maliyet)


# ----------------------------------------------------------------------
# Doğrulama için: Kesin optimum (Held-Karp dinamik programlama)
# ----------------------------------------------------------------------
def kesin_optimum(maliyet_matrisi, baslangic=0):
    """
    Held-Karp algoritması ile TSP'nin KESİN en iyi tur maliyetini hesaplar.
    Karmaşıklık O(n² · 2ⁿ) olduğu için sadece küçük n (≈ 16-18) için uygundur.
    ACO'nun bulduğu sonucun gerçek optimuma ne kadar yakın olduğunu
    göstermek amacıyla kullanılır (ACO yerine geçmez).

    dp[S][j] : başlangıçtan çıkıp S kümesindeki düğümleri gezip j'de biten
               en kısa yolun maliyeti.
    """
    d = np.asarray(maliyet_matrisi, dtype=float)
    n = len(d)
    if n > 18:
        raise ValueError("Held-Karp sadece küçük problemler (n <= 18) için uygundur.")
    digerleri = [i for i in range(n) if i != baslangic]
    N = len(digerleri)
    D = d[np.ix_(digerleri, digerleri)]           # diğer düğümler arası
    bas_den = d[baslangic, digerleri]              # başlangıç -> j
    bas_a = d[digerleri, baslangic]                # j -> başlangıç

    TUM = 1 << N
    dp = np.full((TUM, N), np.inf)
    for j in range(N):
        dp[1 << j, j] = bas_den[j]

    for S in range(1, TUM):
        icinde = [j for j in range(N) if S >> j & 1]
        disinda = [k for k in range(N) if not S >> k & 1]
        if not disinda:
            continue
        # S'de j ile biten yoldan, S dışındaki k'ya geçiş
        adaylar = dp[S, icinde][:, None] + D[np.ix_(icinde, disinda)]
        en_iyi = adaylar.min(axis=0)
        for idx, k in enumerate(disinda):
            T = S | (1 << k)
            if en_iyi[idx] < dp[T, k]:
                dp[T, k] = en_iyi[idx]

    return float(min(dp[TUM - 1, j] + bas_a[j] for j in range(N)))
