"""Langual fasetlerinden NOVA turetme -- kural taslagi.

TURKOMP'ta NOVA etiketi yok. Ama NBS'nin yarisi islenme eksenine dayaniyor,
yani 645 gidayi skorlayacaksam NOVA'yi bir yerden uretmem lazim. Uc yol vardi:

  elle etiketlemek   645 gidayi tek tek isaretlemek. Yapilabilir ama oznel.
                     Butun projenin merkezine "etiketler guvenilir mi" sorusunu
                     koymusken kendi elle etiketimi sorgusuz kabul edemem.
  modeli kosturmak   LightGBM OFF'un paketli urunleri uzerinde egitildi.
                     Cig acur ve Van yogurdu dagilim disi. Guvenilmez.
  Langual'dan        TURKOMP her gidaya zaten ~18 Langual kodu atamis. Bu
                     kodlar gidanin nasil islendigini yapisal olarak tasiyor.

Bu dosya ucuncusu. Kural taslagi -- son dogrulama veri gelince yapilacak.

FASET YAPISI
Langual her gidayi fasetlere ayirip kodluyor. Islenme sinyali su dortte:

  F  isil islem derecesi      F0003 isil islem yok / F0022 isil islem gormus
  G  pisirme yontemi
  H  uygulanan islem          NOVA'nin ta kendisi (asagida)
  J  koruma yontemi           fermentasyon, kimyasal, su aktivitesi dusurme
  Z  ek ozellikler            Z0112 gida sanayisi tarafindan hazirlanan

H faseti tek basina NOVA'nin eksenini veriyor. Dogrudan alt terimleri:
bilesen cikarilmis, bilesen ikame edilmis, gida modifiye edilmis, bilesen
eklenmis, islem uygulanmamis. NOVA 4'un tanimi zaten "ev mutfaginda
kullanilmayan maddelerle formulasyon" -- yani bilesen ikamesi ve ekleme.

TUZAK: TURKOMP'un TURKCE CEVIRISINE GUVENILMEZ
Sizma zeytinyaginin H kodu H0001. TURKOMP bunu "ISLEM UYGULANMAMIS" diye
cevirmis. Langual'da H0001 = TREATMENT APPLIED NOT KNOWN, yani "bilinmiyor".
Ikisi ayni sey degil. Cevirye dayanip kural yazsaydim zeytinyagini NOVA 1
sayardim -- oysa bilgi yoklugu, islem yoklugu degil.

Ayni tuzak H0003'te tersine calisiyor: o gercekten "islem uygulanmamis".
Iki kod, neredeyse ayni Turkce, zit anlam. Bu yuzden asagidaki tablodaki
her ad Langual'in kendi tezorundan alindi, TURKOMP'tan degil.
https://www.langual.org/langual_thesaurus.asp

CIKTI NEDEN KUME
Tek sayi dondurmuyorum. H0225 "bilesen eklenmis" diyor ama neyin eklendigini
soylemiyor -- tuz eklenmisse NOVA 3, renklendirici eklenmisse NOVA 4. Alt
kodu gormeden ayirt edilemez. Bu durumda {3, 4} donuyorum.

Projenin geri kalaninda da boyle yapiyoruz: model emin degilse skor
bastirilmiyor, bant tasiniyor (bkz. src/kalibrasyon.py, src/conformal.py).
Kural emin degilse de aynisi olmali. "Bilmiyorum"u tek sayiya yuvarlamak,
belirsizligi yok etmez, sadece gizler.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# --------------------------------------------------------------------------
# Faset kokleri. Langual'dan dogrulandi (2026-08-05).
# --------------------------------------------------------------------------
FASETLER = {
    "A": "urun tipi",
    "B": "gida kaynagi",
    "C": "bitki/hayvanin hangi kismi",
    "E": "fiziksel durum, sekil, form",
    "F": "isil islem derecesi",
    "G": "pisirme yontemi",
    "H": "uygulanan islem",
    "J": "koruma yontemi",
    "K": "paketleme ortami",
    "M": "kap veya ambalaj",
    "N": "gida temas yuzeyi",
    "P": "tuketici grubu / beslenme amaci / etiket iddiasi",
    "R": "cografi yer ve bolge",
    "Z": "ek ozellikler",
}

# Islenme tasiyan fasetler. Geri kalani NOVA icin gurultu.
ISLENME_FASETLERI = ("F", "G", "H", "J", "Z")

KOD_DESENI = re.compile(r"^[A-Z]\d{4}$")

# --------------------------------------------------------------------------
# Dogrulanmis kodlar. Adlar Langual tezorundan, TURKOMP cevirisinden DEGIL.
# --------------------------------------------------------------------------

# H -- uygulanan islem. NOVA'nin ana ekseni.
H_ISLEM_YOK = "H0003"        # NO TREATMENT APPLIED
H_BILINMIYOR = "H0001"       # TREATMENT APPLIED NOT KNOWN  <- tuzak
H_BILESEN_CIKARILDI = "H0238"   # COMPONENT REMOVED
H_BILESEN_IKAME = "H0103"       # COMPONENT SUBSTITUTED
H_MODIFIYE = "H0141"            # FOOD MODIFIED
H_BILESEN_EKLENDI = "H0225"     # INGREDIENT ADDED
H_SU_DEGISIMI = "H0254"         # WATER ADDED OR REMOVED

# F -- isil islem derecesi.
F_BILINMIYOR = "F0001"       # EXTENT OF HEAT TREATMENT NOT KNOWN
F_ISIL_ISLEM = "F0022"       # HEAT-TREATED
F_ISIL_KARISIK = "F0023"     # HEAT-TREATED, MULTIPLE COMPONENTS
F_ISIL_YOK = "F0003"         # NOT HEAT-TREATED

# J -- koruma yontemi.
J_KORUMA_YOK = "J0003"       # NO PRESERVATION METHOD USED
J_BILINMIYOR = "J0001"       # PRESERVATION METHOD NOT KNOWN
J_BAHARAT = "J0153"          # PRESERVED BY ADDING SPICES OR EXTRACTS
J_KIMYASAL = "J0109"         # PRESERVED BY CHEMICALS
J_SOGUTMA = "J0142"          # PRESERVED BY CHILLING OR FREEZING
J_FERMENTASYON = "J0104"     # PRESERVED BY FERMENTATION
J_FILTRASYON = "J0121"       # PRESERVED BY FILTRATION
J_ISIL = "J0120"             # PRESERVED BY HEAT TREATMENT
J_ISINLAMA = "J0138"         # PRESERVED BY IRRADIATION
J_DIGER = "J0004"            # PRESERVED BY OTHER METHOD
J_SU_AKTIVITESI = "J0145"    # PRESERVED BY REDUCING WATER ACTIVITY
J_ATMOSFER = "J0111"         # PRESERVED BY STORAGE IN MODIFIED ATMOSPHERE
J_YUKSEK_BASINC = "J0160"    # STERILIZED BY ULTRA HIGH PRESSURE

# Z -- ek ozellikler.
Z_SANAYI = "Z0112"           # FOOD INDUSTRY PREPARED

# A -- urun tipi.
A_YAG = "A0453"              # FATS AND OILS (CIAA)
A_RAFINE = "A0129"           # rafine ve kismen rafine edilmis gida
#   NOT: A0129'un adi TURKOMP cevirisinden alindi, Langual'dan teyit
#   EDILMEDI. Kural bu koda dayaniyorsa once teyit et. ACIK-L1.

# --------------------------------------------------------------------------
# Kural tablolari
# --------------------------------------------------------------------------

# NOVA 2 -- mutfak bilesenleri. src/mutfak.py'nin kapsamiyla ayni kume.
# Langual bagimsiz olarak ayni ayrimi yapiyor; MBS tasarimini disaridan
# dogruluyor. Su an yalnizca yag ekseni dogrulandi; tuz ve seker urun
# tipi kodlari veri gelince eklenecek. ACIK-L2.
MUTFAK_BILESENI = frozenset({A_YAG})

# NOVA 3 -- koruma amacli islem. Gida hala taninabilir bir gida.
KORUMA_ISLEMI = frozenset({
    J_BAHARAT, J_FERMENTASYON, J_ISIL, J_SU_AKTIVITESI, J_DIGER,
})

# NOVA 1 ile bagdasan koruma. NOVA tanimi sogutma, dondurma, filtrasyon ve
# atmosfer paketlemeyi "az islenmis" sayiyor -- gidanin dogasi degismiyor.
MINIMAL_KORUMA = frozenset({
    J_KORUMA_YOK, J_SOGUTMA, J_FILTRASYON, J_ATMOSFER,
    J_ISINLAMA, J_YUKSEK_BASINC,
})

# NOVA 4 -- ev mutfaginda kullanilmayan maddelerle formulasyon.
ULTRA_KANITI = frozenset({H_BILESEN_IKAME, H_MODIFIYE})

# Neyin eklendigini soylemeyen kodlar. Tuz mu renklendirici mi belli degil.
AYIRT_EDILEMEYEN_EKLEME = frozenset({H_BILESEN_EKLENDI})

# "Bilgi yok" kodlari. Bunlar kanit degil, kanit yoklugu.
BILINMIYOR = frozenset({H_BILINMIYOR, F_BILINMIYOR, J_BILINMIYOR, "G0001"})

TUM_NOVA = frozenset({1, 2, 3, 4})


@dataclass(frozen=True)
class NovaTahmini:
    """Kuralin ciktisi.

    olasi   mumkun NOVA siniflari. Tek elemanliysa kural emin.
    gerekce insan okuyacak tek cumle.
    kanit   karari suruklyen kodlar.
    """

    olasi: frozenset[int]
    gerekce: str
    kanit: tuple[str, ...]

    @property
    def kesin(self) -> bool:
        return len(self.olasi) == 1

    @property
    def nova(self) -> int | None:
        """Kesinse sinif, degilse None. Bant tasinacaksa `olasi`ya bak."""
        return next(iter(self.olasi)) if self.kesin else None


def fasetle(kodlar: list[str]) -> dict[str, set[str]]:
    """Kod listesini fasetlere ayirir. Bicimsiz kodlar sessizce atilmaz."""
    gecersiz = [k for k in kodlar if not KOD_DESENI.match(k)]
    if gecersiz:
        raise ValueError(f"Langual kodu bicimi bozuk: {gecersiz}")

    grup: dict[str, set[str]] = {}
    for k in kodlar:
        grup.setdefault(k[0], set()).add(k)
    return grup


def nova_tahmin(kodlar: list[str]) -> NovaTahmini:
    """Langual kodlarindan NOVA sinifi cikarir.

    Sira onemli ve keyfi degil. Mutfak bileseni kontrolu ULTRA kontrolunden
    once geliyor, cunku sizma zeytinyagi hem A0453 (yag) hem Z0112 (sanayi
    tarafindan hazirlanan) tasiyor. Z0112'ye once baksaydim zeytinyagi
    NOVA 4 cikardi. Sanayide uretilmis olmak ultra-islenmis olmak demek
    degil; NOVA 2'nin tanimi zaten "dogadan cikarilan mutfak bileseni".
    """
    f = fasetle(kodlar)
    h = f.get("H", set())
    j = f.get("J", set())
    fs = f.get("F", set())
    a = f.get("A", set())
    z = f.get("Z", set())

    # 1. Mutfak bileseni mi? Digerlerinden once.
    mutfak = a & MUTFAK_BILESENI
    if mutfak:
        return NovaTahmini(
            frozenset({2}),
            "urun tipi mutfak bileseni (yag); sanayide uretilmis olmasi "
            "bunu degistirmiyor",
            tuple(sorted(mutfak)),
        )

    # 2. Ultra-islenme kaniti var mi?
    ultra = h & ULTRA_KANITI
    if ultra:
        return NovaTahmini(
            frozenset({4}),
            "bilesen ikamesi veya gida modifikasyonu -- ev mutfaginda "
            "yapilmayan islem",
            tuple(sorted(ultra)),
        )

    # 3. Bilesen eklenmis ama ne eklendigi belli degil. Ayirt edilemiyor.
    if h & AYIRT_EDILEMEYEN_EKLEME:
        return NovaTahmini(
            frozenset({3, 4}),
            "bilesen eklenmis; eklenen madde mutfak bileseni mi katki "
            "maddesi mi alt koddan okunmali",
            tuple(sorted(h & AYIRT_EDILEMEYEN_EKLEME)),
        )

    # 4. Koruma amacli islem var mi?
    koruma = j & KORUMA_ISLEMI
    if koruma:
        return NovaTahmini(
            frozenset({3}),
            "koruma amacli islem; gida hala taninabilir halde",
            tuple(sorted(koruma)),
        )

    # 5. Hicbir islem yok mu? Uc kosul birden aranir.
    islem_yok = H_ISLEM_YOK in h
    isil_yok = F_ISIL_YOK in fs
    koruma_minimal = bool(j & MINIMAL_KORUMA)
    if islem_yok and isil_yok and koruma_minimal:
        return NovaTahmini(
            frozenset({1}),
            "islem yok, isil islem yok, koruma minimal",
            (H_ISLEM_YOK, F_ISIL_YOK),
        )

    # 6. Karar verilemiyor. Neyin eksik oldugunu soyle.
    eksik = sorted((h | j | fs) & BILINMIYOR)
    if eksik:
        return NovaTahmini(
            TUM_NOVA,
            "faset degerleri 'bilinmiyor'; kanit yoklugu islem yoklugu "
            "degil, sinif daraltilamiyor",
            tuple(eksik),
        )

    # Islem yok ama minimal koruma da dogrulanmadi -- 1 mi 3 mu belirsiz.
    if islem_yok and isil_yok:
        return NovaTahmini(
            frozenset({1, 3}),
            "islem ve isil islem yok ama koruma yontemi dogrulanmadi",
            (H_ISLEM_YOK, F_ISIL_YOK),
        )

    return NovaTahmini(
        TUM_NOVA,
        "islenme fasetlerinde karara yetecek kod yok",
        tuple(sorted(z)) or (),
    )


def kapsam_raporu(kayitlar: dict[str, list[str]]) -> dict[str, object]:
    """Kural kac kayitta karar verebiliyor?

    Veri gelince ilk kosulacak sey bu. Kesinlik orani dusukse kural
    kullanilamaz demektir ve elle etiketlemeye donulur -- bunu 645 gidanin
    tamamini etiketlemeden once bilmek istiyorum.
    """
    dagilim: dict[str, int] = {}
    kesin = 0
    for kodlar in kayitlar.values():
        t = nova_tahmin(kodlar)
        anahtar = "".join(str(x) for x in sorted(t.olasi))
        dagilim[anahtar] = dagilim.get(anahtar, 0) + 1
        kesin += t.kesin

    n = len(kayitlar) or 1
    return {
        "n": len(kayitlar),
        "kesin": kesin,
        "kesinlik_orani": kesin / n,
        "dagilim": dict(sorted(dagilim.items(), key=lambda x: -x[1])),
    }
