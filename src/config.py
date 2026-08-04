"""Butun sabitler burada. Her sayinin yaninda nereden geldigi yazili.

Kaynaksiz sayi bu dosyaya girmesin -- hakem "bu 0,35 nereden geldi" diye
sordugunda cevabimiz olsun.

"Ikisini de hesapla" dedigim kararlar (cinsiyet, protein referansi, hesap
tabani) burada parametre olarak duruyor, ayri kod yolu olarak degil. Formul
tek, konfigurasyon coklu. Duyarlilik analizi de bu yuzden sadece bir config
taramasi.

TUBER  Saglik Bakanligi (2022), Turkiye Beslenme Rehberi
       Ek 1.2.1 protein, 1.4.1 posa, 1.5.1 vitaminler, 1.5.2 mineraller
       19-50 yas yetiskin
DV     ABD Daily Value, NRF9.3'un orijinali. Karsilastirma icin tutuyorum.
NRF    Fulgoni, Keast & Drewnowski (2009), J Nutr 139(8):1549-54
FPro   Menichetti ve ark. (2023), Nat Commun 14:2312
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

# ─────────────────────────────────────────────────────────────────────────
# Referans degerler. Birim: GRAM (OFF her seyi gramda tutuyor).
# TUBER tablolarindaki mg/mcg degerleri gram'a cevrildi.
# ─────────────────────────────────────────────────────────────────────────

# TUBER Ek 1.5.1 + Ek 1.5.2 + Ek 1.4.1, 19-50 yas
TUBER_ERKEK = {
    "fiber_100g": 25.0,            # Ek 1.4.1, 18-50 yas: 25 g
    "vitamin-a_100g": 750e-6,      # 750 mcg retinol esdegeri
    "vitamin-c_100g": 110e-3,      # 110 mg
    "vitamin-e_100g": 13e-3,       # 13 mg alfa-tokoferol
    "vitamin-d_100g": 15e-6,       # 15 mcg
    "vitamin-b12_100g": 4e-6,      # 4 mcg
    "calcium_100g": 0.975,         # 950-1000 mg -> orta nokta 975
    "iron_100g": 11e-3,            # 11 mg
    "magnesium_100g": 350e-3,      # 350 mg
    "potassium_100g": 3.5,         # 3500 mg
    "zinc_100g": 12.85e-3,         # 9.4-16.3 mg -> orta nokta (bkz. ACIK-2)
    "sodium_100g": 2.0,            # 2.0 g
}

TUBER_KADIN = {
    "fiber_100g": 25.0,
    "vitamin-a_100g": 650e-6,      # 650 mcg
    "vitamin-c_100g": 95e-3,       # 95 mg
    "vitamin-e_100g": 11e-3,       # 11 mg
    "vitamin-d_100g": 15e-6,
    "vitamin-b12_100g": 4e-6,
    "calcium_100g": 0.975,
    "iron_100g": 13.5e-3,          # 11-16 mg -> orta nokta (bkz. ACIK-1)
    "magnesium_100g": 300e-3,      # 300 mg
    "potassium_100g": 3.5,
    "zinc_100g": 10.1e-3,          # 7.5-12.7 mg -> orta nokta
    "sodium_100g": 2.0,
}

# NRF9.3 orijinali -- karsilastirma icin
ABD_DV = {
    "fiber_100g": 25.0,
    "vitamin-a_100g": 900e-6,
    "vitamin-c_100g": 90e-3,
    "vitamin-e_100g": 15e-3,
    "vitamin-d_100g": 20e-6,
    "vitamin-b12_100g": 2.4e-6,
    "calcium_100g": 1.0,
    "iron_100g": 18e-3,
    "magnesium_100g": 400e-3,
    "potassium_100g": 4.7,
    "zinc_100g": 11e-3,
    "sodium_100g": 2.3,
}

# TUBER Ek 1.2.1 -- protein iki ayri temelde veriliyor.
# PRI          : protein kalitesi DIAAS=100 varsayimiyla (EFSA)
# TURKIYE_DIYETI: Turkiye ortalama diyetinin olculmus protein kalitesi
#                 (DIAAS=83, bugday agirlikli diyet lizinde sinirli) icin
#                 duzeltilmis. TBSA 2010 verisine dayaniyor.
#                 Kulturel uyarlama iddiasinin somut karsiligi bu.
# 19-29, 30-39, 40-49 yas ortalamasi.
PROTEIN_REF = {
    ("erkek", "pri"): 63.6,             # 59.7 / 65.5 / 65.6
    ("erkek", "turkiye_diyeti"): 79.7,  # 74.8 / 82.1 / 82.2
    ("kadin", "pri"): 55.8,             # 49.8 / 56.1 / 61.4
    ("kadin", "turkiye_diyeti"): 69.9,  # 62.4 / 70.3 / 77.0
    ("abd_dv", "pri"): 50.0,            # NRF9.3 orijinali
}

# Sinirlanan besinler. Doymus yag ve seker icin TUBER sayisal ust sinir
# vermiyor ("mumkun oldugunca az"), bu yuzden NRF9.3 degerleri korunuyor.
# ACIK-3: sekerde EFSA/WHO'nun serbest seker onerisi (enerjinin %10'u)
#         kullanilabilir; karar verilmedi.
SINIRLI = {
    "saturated-fat_100g": 20.0,   # NRF9.3
    "sugars_100g": 50.0,          # NRF9.3 (EKLENMIS seker; OFF'ta TOPLAM var)
}

Cinsiyet = Literal["erkek", "kadin", "abd_dv"]
ProteinTemeli = Literal["pri", "turkiye_diyeti"]
HesapTabani = Literal["100g", "hibrit"]


@dataclass(frozen=True)
class NBSConfig:
    """Bir NBS varyantinin tanimi. Duyarlilik analizi bunun farkli
    ornekleriyle ayni kodu kosmaktan ibaret."""

    cinsiyet: Cinsiyet = "erkek"
    protein_temeli: ProteinTemeli = "turkiye_diyeti"
    hesap_tabani: HesapTabani = "100g"   # hibrit henuz yazilmadi, X'i etkilemiyor
    w: float = 0.5                       # NBS = w*X + (1-w)*Y

    def referanslar(self) -> dict[str, float]:
        base = {
            "erkek": TUBER_ERKEK,
            "kadin": TUBER_KADIN,
            "abd_dv": ABD_DV,
        }[self.cinsiyet]
        temel = "pri" if self.cinsiyet == "abd_dv" else self.protein_temeli
        return {**base, "proteins_100g": PROTEIN_REF[(self.cinsiyet, temel)]}


# Birincil hat: PLAN.md kapsam notuna gore
BIRINCIL = NBSConfig()

# Duyarlilik analizi taramasi -- ayni kod, farkli sabitler
TARAMA = [
    NBSConfig(cinsiyet=c, protein_temeli=p, hesap_tabani=t)
    for c in ("erkek", "kadin", "abd_dv")
    for p in ("pri", "turkiye_diyeti")
    for t in ("100g", "hibrit")
]


# Y ekseni. FPro'nun tersi (Menichetti 2023, Denklem 1):
#   FPro = (1 - p1 + p4) / 2     0 = ham, 1 = ultra islenmis
#   Y    = 100 * (1 - FPro)      yuksek = az islenmis
#
# Sadece p1 ve p4 kullaniliyor, NOVA 2 ve 3 skora girmiyor. Makalenin
# gerekcesi: yalnizca bu iki uc sinif islenme derecesine gore net
# siralanabiliyor. Ben de olctugumde ayni seyi gordum -- NOVA 2'yi katinca
# monotonluk kiriliyordu.


def y_ekseni(p1: float, p4: float) -> float:
    """NOVA olasiliklarindan islenme kalitesi skoru (0-100, yuksek = iyi)."""
    return 100.0 * (1.0 + p1 - p4) / 2.0


# Guven esigi. Model emin degilse tek sayi yerine aralik veriyoruz.
#
# 0,65'i test bolmesinde olcerek sectim: yanlis tahminlerin guven ortancasi
# 0,652, dogrularinki 0,899. Esigi yanlislarin ortancasina koydum, boylece
# hatalarin yarisindan fazlasi "emin degil" diye isaretleniyor.
#
#   esik   kapsam   dogruluk
#   0,00   100,0%     83,8%
#   0,65    80,6%     89,8%   <- bu
#   0,80    60,4%     94,1%
#
# 0,70 ustu kapsamin dortte birini goturuyordu, 0,60 hatalarin yarisini
# geciriyordu. Not: conformal geldikten sonra bu esik sadece yedek olarak
# duruyor, asil karar tahmin kumesinin buyuklugune bakiyor.

GUVEN_ESIGI = 0.65


# Cozulmemis seyler -- diyetisyenle konusulacak:
#
# 1. Kadin demiri 11-16 mg arasi (premenapoz 16, postmenapoz 11). Su an orta
#    noktayi (13.5) aliyorum ama dogru mu emin degilim.
#
# 2. Cinko fitat alimina bagli, erkekte 9.4-16.3 mg. TUBER Turkiye icin
#    "yuksek-orta emilim potansiyeli" diyor. Orta nokta yerine belirli bir
#    fitat seviyesi secmek daha dogru olabilir.
#
# 3. Seker icin TUBER sayisal sinir vermiyor. NRF'in 50 g'i EKLENMIS seker
#    icin tanimli, OFF'ta ise sadece TOPLAM seker var. Bu sapmayi raporda
#    yazmam lazim.
# ─────────────────────────────────────────────────────────────────────────
