"""Referans degerler ve formul sabitleri -- tek kaynak.

Buradaki her sayinin yaninda kaynagi yazar. Kaynaksiz sayi bu dosyaya girmez;
girerse formul savunulamaz hale gelir.

TASARIM NOTU
    "Ikisini de hesapla" kararlari (cinsiyet seti, protein referansi, hesap
    tabani) burada PARAMETRE olarak duruyor -- ayri kod yollari olarak degil.
    Formul tek, konfigurasyon coklu. Duyarlilik analizi bir config taramasi,
    paralel gelistirme degil.

KAYNAKLAR
    TUBER  T.C. Saglik Bakanligi (2022). Turkiye Beslenme Rehberi 2022.
           Ek 1.2.1 (protein), Ek 1.4.1 (posa/lif), Ek 1.5.1 (vitaminler),
           Ek 1.5.2 (mineraller). 19-50 yas yetiskin degerleri.
    DV     ABD Daily Value -- NRF9.3'un orijinalinde kullanilan referans.
           Karsilastirma icin tutuluyor.
    NRF    Fulgoni, Keast & Drewnowski (2009), J Nutr 139(8):1549-54.
    FPRO   Menichetti ve ark. (2023), Nat Commun 14:2312.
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
    """Bir NBS varyantinin tam tanimi.

    Duyarlilik analizi = bu nesnenin farkli ornekleriyle ayni kodu kosmak.
    """

    cinsiyet: Cinsiyet = "erkek"
    protein_temeli: ProteinTemeli = "turkiye_diyeti"
    hesap_tabani: HesapTabani = "100g"
    w: float = 0.5           # NBS = w*X + (1-w)*Y
    telafi_sinirli: bool = False   # karar: tam telafi (Y zaten ceza veriyor)

    def referanslar(self) -> dict[str, float]:
        base = {
            "erkek": TUBER_ERKEK,
            "kadin": TUBER_KADIN,
            "abd_dv": ABD_DV,
        }[self.cinsiyet]
        temel = "pri" if self.cinsiyet == "abd_dv" else self.protein_temeli
        return {**base, "proteins_100g": PROTEIN_REF[(self.cinsiyet, temel)]}

    def ad(self) -> str:
        return f"{self.cinsiyet}-{self.protein_temeli}-{self.hesap_tabani}"


# Birincil hat: PLAN.md kapsam notuna gore
BIRINCIL = NBSConfig()

# Duyarlilik analizi taramasi -- ayni kod, farkli sabitler
TARAMA = [
    NBSConfig(cinsiyet=c, protein_temeli=p, hesap_tabani=t)
    for c in ("erkek", "kadin", "abd_dv")
    for p in ("pri", "turkiye_diyeti")
    for t in ("100g", "hibrit")
]


# ─────────────────────────────────────────────────────────────────────────
# Y ekseni -- FPro (Menichetti ve ark. 2023, Denklem 1)
#
#     FPro = (1 - p1 + p4) / 2          0 = ham, 1 = ultra islenmis
#     Y    = 100 * (1 - FPro)           yuksek = az islenmis
#
# Yalnizca uc siniflar kullaniliyor; NOVA 2 ve 3 olasiliklari skora
# girmiyor. Gerekce: yalnizca bu ikisi artan islenmeye gore net siralanabilir.
# ─────────────────────────────────────────────────────────────────────────


def y_ekseni(p1: float, p4: float) -> float:
    """NOVA olasiliklarindan islenme kalitesi skoru (0-100, yuksek = iyi)."""
    return 100.0 * (1.0 + p1 - p4) / 2.0


# ─────────────────────────────────────────────────────────────────────────
# Guven esigi -- model emin degilse skor uretilmez
#
# NEDEN VAR
#     Tahmin edip yanilan bir sistem, "bilmiyorum" diyebilen sistemden daha
#     az guvenilirdir. Kural tabanli rakiplerde belirsizlik kavrami yok.
#
# NEDEN 0,65
#     Test bolmesinde (n=45.778) olculdu:
#         yanlis tahminlerin guven ortancasi : 0,652
#         dogru  tahminlerin guven ortancasi : 0,899
#     Esik, yanlis tahminlerin ortancasina konuldu; boylece hatalarin
#     yarisindan fazlasi eleniyor. Keyfi degil, olculmus kesim noktasi.
#
#         esik   kapsam   dogruluk
#         0,00   100,0%     83,8%
#         0,60    86,5%     88,4%
#         0,65    80,6%     89,8%   <- secilen
#         0,70    74,3%     91,4%
#         0,80    60,4%     94,1%
#
#     0,70 ve ustu kapsamin dortte birini kaybettiriyor; 0,60 hatalarin
#     yarisini geciriyor. 0,65 ikisinin arasindaki denge.
#
# NASIL DEGISTIRILIR
#     Bu sabit degistirilirse src/duyarlilik.py yeniden kosulmali ve
#     kapsam/dogruluk tablosu guncellenmelidir.
# ─────────────────────────────────────────────────────────────────────────

GUVEN_ESIGI = 0.65


# ─────────────────────────────────────────────────────────────────────────
# ACIK KARARLAR -- kod yazilmadan once cevaplanmali
#
# ACIK-1  Kadin demir referansi 11-16 mg araliginda (premenapoz 16,
#         postmenapoz 11). Su an orta nokta 13.5 kullaniliyor. Dogru mu?
#
# ACIK-2  Cinko referansi fitat alimina bagli (erkek 9.4-16.3 mg).
#         TUBER Turkiye icin "yuksek-orta emilim potansiyeli" diyor.
#         Orta nokta yerine belirli bir fitat seviyesi secilmeli mi?
#
# ACIK-3  Seker: TUBER sayisal ust sinir vermiyor. NRF9.3'un 50 g'i
#         EKLENMIS seker icin; OFF'ta yalnizca TOPLAM seker var.
#         Bu sapma raporda beyan edilmeli.
#
# ACIK-4  Yonlendirme kurali: etiketsiz urun ana olcege mi mutfak
#         olcegine mi gidecek? (bkz. docs/decisions.md adim 2)
#
# ACIK-5  Guven esigi: model emin degilse skor verilmemeli. Esik nasil?
# ─────────────────────────────────────────────────────────────────────────
