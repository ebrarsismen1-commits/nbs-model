"""NBS formulu -- OGRENILMEZ, HESAPLANIR.

    NBS = w * X + (1 - w) * Y

    X  besin yogunlugu   NRF9.3 yapisi + TUBER referans degerleri
    Y  islenme kalitesi  FPro (Menichetti ve ark. 2023, Denklem 1)

Bu dosyadaki hicbir sayi modele tahmin ettirilmez. Model yalnizca NOVA
siniflandirmasi yapar; onun urettigi p1 ve p4 buraya girdi olarak gelir.

TASARIM KURALI -- SESSIZ VARSAYIM YASAK
    Fonksiyonlar cıplak sayi dondurmez, `NBSSonuc` dondurur. Veri eksikse
    skor uretilmez; `durum` alani nedenini tasir.

    Gerekce: onceki uygulamada eksik degerler sessizce 0.5'e (medyan)
    ceviriliyordu. Hicbir besin verisi olmayan bir urun bu yuzden
    NBS = 50 aliyordu -- "orta kalite" gibi gorunen bir sayi, aslinda
    hicbir bilgi yokken. Skorlama sisteminde bu kabul edilemez.

KAYNAKLAR
    NRF9.3   Fulgoni, Keast & Drewnowski (2009), J Nutr 139(8):1549-54.
    FPro     Menichetti ve ark. (2023), Nat Commun 14:2312, Denklem 1.
    TUBER    T.C. Saglik Bakanligi (2022), Turkiye Beslenme Rehberi.
    Manual   Drewnowski & Fulgoni (2021), Adv Nutr -- 10 adimli prosedur.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Mapping

from .config import GUVEN_ESIGI, SINIRLI, NBSConfig, y_ekseni

# ─────────────────────────────────────────────────────────────────────────
# Besin kumeleri
# ─────────────────────────────────────────────────────────────────────────

# NRF9.3'un dokuz tesvik edilen besini
TESVIK_TAM: tuple[str, ...] = (
    "proteins_100g",
    "fiber_100g",
    "vitamin-a_100g",
    "vitamin-c_100g",
    "vitamin-e_100g",
    "calcium_100g",
    "iron_100g",
    "magnesium_100g",
    "potassium_100g",
)

# Yalnizca makro -- mikro besinler %50-60 dolu oldugu icin tam profil
# urunlerin yarisini disarida birakiyor. Iki profil ayri raporlanir.
TESVIK_MAKRO: tuple[str, ...] = ("proteins_100g", "fiber_100g")

# NRF9.3'un uc sinirlanan besini
SINIRLANAN: tuple[str, ...] = (
    "saturated-fat_100g",
    "sugars_100g",
    "sodium_100g",
)

Profil = Literal["makro", "tam"]
Durum = Literal["tamam", "aralikli", "eksik_veri", "mutfak_bileseni"]


def tesvik_listesi(profil: Profil) -> tuple[str, ...]:
    return TESVIK_TAM if profil == "tam" else TESVIK_MAKRO


# ─────────────────────────────────────────────────────────────────────────
# Sonuc tipi -- ciplak sayi asla dondurulmez
# ─────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class NBSSonuc:
    """Bir urunun skoru ve o skorun ne kadar guvenilir oldugu.

    `nbs is None` ise skor uretilmemistir; `durum` nedenini soyler.
    Cagiran taraf bu alani kontrol etmek zorundadir.
    """

    x: float | None = None
    y: float | None = None
    nbs: float | None = None
    nbs_alt: float | None = None
    nbs_ust: float | None = None
    guven: float | None = None
    ham_nrf: float | None = None
    profil: Profil = "makro"
    durum: Durum = "tamam"
    eksik: tuple[str, ...] = field(default_factory=tuple)

    @property
    def gecerli(self) -> bool:
        return self.nbs is not None

    @property
    def bant(self) -> float | None:
        """Belirsizlik bandinin genisligi (puan)."""
        if self.nbs_alt is None or self.nbs_ust is None:
            return None
        return self.nbs_ust - self.nbs_alt

    @property
    def kesin(self) -> bool:
        """Model bu urunde emin mi? Arayuz buna gore tek sayi ya da
        aralik gosterir."""
        return self.durum == "tamam"


# ─────────────────────────────────────────────────────────────────────────
# X ekseni -- besin yogunlugu
# ─────────────────────────────────────────────────────────────────────────


def ham_nrf(
    besinler: Mapping[str, float | None],
    cfg: NBSConfig,
    profil: Profil = "makro",
) -> tuple[float, tuple[str, ...]]:
    """NRF ham skoru ve eksik besinlerin listesi.

    Her besin referans degerine bolunur ve %100'de kirpilir (NRF9.3
    kurali: bir besinden gunluk ihtiyacin fazlasini almak ek puan
    getirmez). Tesvik edilenler toplanir, sinirlananlar cikarilir.

    Eksik besin YOK SAYILMAZ -- listesi geri dondurulur, karari cagiran
    verir.
    """
    ref = cfg.referanslar()
    tesvik = tesvik_listesi(profil)
    eksik: list[str] = []

    def katki(ad: str) -> float:
        deger = besinler.get(ad)
        if deger is None:
            eksik.append(ad)
            return 0.0
        rd = ref.get(ad) or SINIRLI.get(ad)
        if not rd:
            raise KeyError(f"{ad} icin referans deger tanimli degil")
        return min(deger / rd, 1.0)

    arti = sum(katki(a) for a in tesvik)
    eksi = sum(katki(a) for a in SINIRLANAN)
    return arti - eksi, tuple(eksik)


def olcek_sinirlari(cfg: NBSConfig, profil: Profil) -> tuple[float, float]:
    """Dondurulmus kalibrasyon sinirlari (src/kalibrasyon.json).

    Teorik aralik kullanilmiyor. Olculen dagilim teorik araligin ucte
    birini kullaniyordu ve butun urunler 55-60 bandina sikisiyordu.
    Sinirlar veriden bir kez olculup sabitlendi; her kosuda yeniden
    hesaplanmiyor, aksi halde ayni urun farkli dump'ta farkli skor alirdi.
    """
    from .kalibrasyon import yukle

    temel = "pri" if cfg.cinsiyet == "abd_dv" else cfg.protein_temeli
    anahtar = f"{profil}|{cfg.cinsiyet}|{temel}"
    sinirlar = yukle()
    if anahtar not in sinirlar:
        raise KeyError(
            f"'{anahtar}' icin kalibrasyon yok. "
            "Once: python -m src.kalibrasyon"
        )
    s = sinirlar[anahtar]
    return float(s["alt"]), float(s["ust"])


def olcekle(ham: float, alt: float, ust: float) -> float:
    """Ham NRF -> 0-100. Sinir disi kirpilir."""
    x = 100.0 * (ham - alt) / (ust - alt)
    return max(0.0, min(100.0, x))


def x_ekseni(
    besinler: Mapping[str, float | None],
    cfg: NBSConfig,
    profil: Profil = "makro",
) -> tuple[float, float]:
    """Ham NRF'i 0-100 olcegine tasir. (x, ham) doner."""
    ham, _ = ham_nrf(besinler, cfg, profil)
    alt, ust = olcek_sinirlari(cfg, profil)
    return olcekle(ham, alt, ust), ham


# ─────────────────────────────────────────────────────────────────────────
# Birlestirme
# ─────────────────────────────────────────────────────────────────────────


def x_ekseni_df(df, cfg: NBSConfig, profil: Profil = "makro"):
    """X'in vektorel hali -- 454K satirda satir satir dongu kabul edilemez.

    Skaler `x_ekseni` ile ayni sonucu vermek ZORUNDA; tests/test_nbs.py
    ikisini karsilastirir. Formul iki yerde yasiyor gorunuyor ama tek
    tanim var: burada da referans degerler cfg'den geliyor, kirpma
    kurali ayni.

    Eksik besin iceren satirlar NaN doner -- sessizce doldurulmaz.
    """
    import numpy as np

    ref = cfg.referanslar()
    tesvik = tesvik_listesi(profil)

    def kat(ad: str):
        rd = ref.get(ad) or SINIRLI.get(ad)
        if not rd:
            raise KeyError(f"{ad} icin referans deger tanimli degil")
        return (df[ad] / rd).clip(upper=1.0)

    arti = sum(kat(a) for a in tesvik)
    eksi = sum(kat(a) for a in SINIRLANAN)
    ham = arti - eksi

    alt, ust = olcek_sinirlari(cfg, profil)
    x = (100.0 * (ham - alt) / (ust - alt)).clip(0.0, 100.0)

    gerekli = list(tesvik) + list(SINIRLANAN)
    eksik_maske = df[gerekli].isna().any(axis=1)
    return x.mask(eksik_maske, np.nan), ham.mask(eksik_maske, np.nan)


def nbs_hesapla(
    besinler: Mapping[str, float | None],
    p1: float | None,
    p4: float | None,
    cfg: NBSConfig,
    profil: Profil = "makro",
    p2: float | None = None,
    p3: float | None = None,
    mutfak_esigi: float = 0.5,
    guven_esigi: float = GUVEN_ESIGI,
) -> NBSSonuc:
    """Bir urunun NBS skoru.

    Args:
        besinler: 100 g basina besin degerleri, GRAM cinsinden.
                  Eksik olanlar None olmali -- 0 ile karistirilmamali.
        p1, p4:   Siniflandiricinin NOVA 1 ve NOVA 4 olasiliklari.
        p2:       NOVA 2 olasiligi. `mutfak_esigi`'ni asarsa urun mutfak
                  bileseni sayilir ve ana olcekte skorlanmaz.
        guven_esigi: modelin en yuksek sinif olasiligi bunun altindaysa
                  skor uretilmez. Varsayilan GUVEN_ESIGI = 0,65
                  (gerekce config.py icinde).

    Returns:
        NBSSonuc. Skor her zaman uretilir (veri varsa); model emin degilse
        `durum = "aralikli"` olur ve `nbs_alt`/`nbs_ust` bandi tasir.

        SKOR BASTIRILMAZ. Onceki tasarimda model emin olmadiginda hicbir
        sey donmuyordu; kullanici "belirsiz" goruyordu. Oysa belirsizlik
        yalnizca Y ekseninde -- X besin verisinden kesin hesaplaniyor.
        Bilgiyi atmak yerine bandini gosteriyoruz.
    """
    # Mutfak bileseni yonlendirmesi -- ana olcege girmez.
    # Karar: NOVA 2 ayri olcekte skorlanacak (docs/decisions.md adim 2).
    if p2 is not None and p2 >= mutfak_esigi:
        return NBSSonuc(profil=profil, durum="mutfak_bileseni")

    if p1 is None or p4 is None:
        return NBSSonuc(profil=profil, durum="eksik_veri", eksik=("nova_olasiliklari",))

    _, eksik = ham_nrf(besinler, cfg, profil)
    if eksik:
        return NBSSonuc(profil=profil, durum="eksik_veri", eksik=eksik)

    # Guven, modelin en yuksek sinif olasiligi.
    olasiliklar = [v for v in (p1, p2, p3, p4) if v is not None]
    guven = max(olasiliklar)

    x, ham = x_ekseni(besinler, cfg, profil)
    y = y_ekseni(p1, p4)
    nbs = cfg.w * x + (1.0 - cfg.w) * y

    # Belirsizlik bandi. Ikinci en olasi sinifa dusen kutle en iyi ve en
    # kotu yone kaydirilarak Y'nin oynayabilecegi aralik bulunur.
    # X'te belirsizlik YOK -- besin verisinden hesaplaniyor, model karismiyor.
    ikinci = sorted(olasiliklar)[-2] if len(olasiliklar) > 1 else 0.0
    y_alt = y_ekseni(p1, min(p4 + ikinci, 1.0))
    y_ust = y_ekseni(min(p1 + ikinci, 1.0), p4)

    return NBSSonuc(
        x=x,
        y=y,
        nbs=nbs,
        nbs_alt=cfg.w * x + (1.0 - cfg.w) * y_alt,
        nbs_ust=cfg.w * x + (1.0 - cfg.w) * y_ust,
        guven=guven,
        ham_nrf=ham,
        profil=profil,
        durum="tamam" if guven >= guven_esigi else "aralikli",
    )
