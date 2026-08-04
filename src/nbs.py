"""NBS hesabı. Burada öğrenme yok, sadece formül var.

    NBS = w*X + (1-w)*Y

X = besin yoğunluğu, NRF9.3 yapısı + TÜBER referansları
Y = işlenme, FPro formülü (p1 ve p4'ten geliyor)

Model sadece NOVA tahmin ediyor, olasılıkları buraya girdi olarak geliyor.
NBS'yi tahmin ettirmiyorum -- eski kodda öyleydi ve model formülü ezberliyordu.

Eksik veri varsa skor üretmiyorum, NBSSonuc dönüyor ve durum alanında neden
yazıyor. Eski nbs_calculator.py'de eksik değer sessizce 0.5 sayılıyordu,
hiçbir besin verisi olmayan ürün NBS 50 alıyordu. Onu tekrarlamayalım.

Kaynaklar:
  NRF9.3  Fulgoni, Keast & Drewnowski (2009), J Nutr 139(8):1549-54
  FPro    Menichetti ve ark. (2023), Nat Commun 14:2312, Denklem 1
  TÜBER   Sağlık Bakanlığı (2022), Türkiye Beslenme Rehberi
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Mapping

from .config import GUVEN_ESIGI, SINIRLI, NBSConfig, y_ekseni

# NRF9.3'ün teşvik ettiği 9 besin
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

# Mikrolar %50-60 dolu, tam profil ürünlerin yarısını dışarıda bırakıyor.
# O yüzden sadece makroyla çalışan bir profil de tutuyorum.
TESVIK_MAKRO: tuple[str, ...] = ("proteins_100g", "fiber_100g")

# Sınırlanan 3 besin
SINIRLANAN: tuple[str, ...] = (
    "saturated-fat_100g",
    "sugars_100g",
    "sodium_100g",
)

Profil = Literal["makro", "tam"]
Durum = Literal["tamam", "aralikli", "eksik_veri", "mutfak_bileseni"]


def tesvik_listesi(profil: Profil) -> tuple[str, ...]:
    return TESVIK_TAM if profil == "tam" else TESVIK_MAKRO


@dataclass(frozen=True)
class NBSSonuc:
    """Skor + o skora ne kadar güvenilir olduğu.

    nbs None ise skor üretilmemiş, durum alanı nedeni söylüyor.
    Çağıran taraf kontrol etmek zorunda -- çıplak sayı dönmüyorum ki
    kontrol etmeyi unutmak mümkün olmasın.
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
        """Belirsizlik bandının genişliği, puan cinsinden."""
        if self.nbs_alt is None or self.nbs_ust is None:
            return None
        return self.nbs_ust - self.nbs_alt

    @property
    def kesin(self) -> bool:
        """Model emin mi? Arayüz buna bakıp tek sayı ya da aralık gösterir."""
        return self.durum == "tamam"


# ── X ekseni ─────────────────────────────────────────────────────────


def ham_nrf(
    besinler: Mapping[str, float | None],
    cfg: NBSConfig,
    profil: Profil = "makro",
) -> tuple[float, tuple[str, ...]]:
    """NRF ham skoru + eksik besinlerin listesi.

    Her besini referans değerine bölüp %100'de kırpıyorum. NRF kuralı:
    günlük ihtiyacın fazlasını almak ekstra puan getirmiyor.

    Eksik besini yok saymıyorum, listesini döndürüyorum. Ne yapılacağına
    çağıran karar versin.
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
            raise KeyError(f"{ad} için referans değer tanımlı değil")
        return min(deger / rd, 1.0)

    arti = sum(katki(a) for a in tesvik)
    eksi = sum(katki(a) for a in SINIRLANAN)
    return arti - eksi, tuple(eksik)


def olcek_sinirlari(cfg: NBSConfig, profil: Profil) -> tuple[float, float]:
    """Ölçek sınırları kalibrasyon.json'dan geliyor, dondurulmuş.

    Teorik aralığı kullanmıyorum. Ölçtüğümde veri teorik aralığın yarısını
    bile kullanmıyordu, bütün ürünler 55-60 bandına sıkışıyordu.

    Sınırlar bir kez ölçülüp sabitlendi. Her koşuda yeniden hesaplasaydım
    aynı ürün farklı dump'ta farklı skor alırdı.
    """
    from .kalibrasyon import yukle

    temel = "pri" if cfg.cinsiyet == "abd_dv" else cfg.protein_temeli
    anahtar = f"{profil}|{cfg.cinsiyet}|{temel}"
    sinirlar = yukle()
    if anahtar not in sinirlar:
        raise KeyError(
            f"'{anahtar}' için kalibrasyon yok. Önce: python -m src.kalibrasyon"
        )
    s = sinirlar[anahtar]
    return float(s["alt"]), float(s["ust"])


def olcekle(ham: float, alt: float, ust: float) -> float:
    """Ham NRF -> 0-100. Sınır dışı kırpılıyor."""
    x = 100.0 * (ham - alt) / (ust - alt)
    return max(0.0, min(100.0, x))


def x_ekseni(
    besinler: Mapping[str, float | None],
    cfg: NBSConfig,
    profil: Profil = "makro",
) -> tuple[float, float]:
    """(x, ham) döner."""
    ham, _ = ham_nrf(besinler, cfg, profil)
    alt, ust = olcek_sinirlari(cfg, profil)
    return olcekle(ham, alt, ust), ham


def x_ekseni_df(df, cfg: NBSConfig, profil: Profil = "makro"):
    """X'in vektörel hali. 454K satırda tek tek dönmek olmaz.

    Skaler x_ekseni ile aynı sonucu vermek zorunda, test ikisini
    karşılaştırıyor. Formül iki yerde duruyor gibi görünüyor ama referans
    değerler ikisinde de cfg'den geliyor, kırpma kuralı aynı.

    Eksik besin varsa NaN dönüyor, doldurmuyorum.
    """
    import numpy as np

    ref = cfg.referanslar()
    tesvik = tesvik_listesi(profil)

    def kat(ad: str):
        rd = ref.get(ad) or SINIRLI.get(ad)
        if not rd:
            raise KeyError(f"{ad} için referans değer tanımlı değil")
        return (df[ad] / rd).clip(upper=1.0)

    arti = sum(kat(a) for a in tesvik)
    eksi = sum(kat(a) for a in SINIRLANAN)
    ham = arti - eksi

    alt, ust = olcek_sinirlari(cfg, profil)
    x = (100.0 * (ham - alt) / (ust - alt)).clip(0.0, 100.0)

    gerekli = list(tesvik) + list(SINIRLANAN)
    eksik_maske = df[gerekli].isna().any(axis=1)
    return x.mask(eksik_maske, np.nan), ham.mask(eksik_maske, np.nan)


# ── Birleştirme ──────────────────────────────────────────────────────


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
    """Tek ürün için NBS.

    besinler 100 g başına, gram cinsinden. Eksik olanlar None olmalı,
    0 ile karıştırılmasın -- lifi 0 g olan ürünle lif verisi olmayan ürün
    aynı şey değil.

    p1..p4 sınıflandırıcıdan geliyor. p2 mutfak eşiğini aşarsa ürün mutfak
    bileşeni sayılıyor ve ana ölçekte skorlanmıyor (bkz. decisions.md).

    Skor bastırılmıyor. Model emin değilse durum "aralikli" oluyor ve
    nbs_alt/nbs_ust bandı taşıyor ama sayı yine üretiliyor. Çünkü
    belirsizlik sadece Y'de; X besin verisinden kesin hesaplanıyor,
    ikisini birden atmak bilgiyi çöpe atmak olurdu.
    """
    if p2 is not None and p2 >= mutfak_esigi:
        return NBSSonuc(profil=profil, durum="mutfak_bileseni")

    if p1 is None or p4 is None:
        return NBSSonuc(
            profil=profil, durum="eksik_veri", eksik=("nova_olasiliklari",)
        )

    _, eksik = ham_nrf(besinler, cfg, profil)
    if eksik:
        return NBSSonuc(profil=profil, durum="eksik_veri", eksik=eksik)

    olasiliklar = [v for v in (p1, p2, p3, p4) if v is not None]
    guven = max(olasiliklar)

    x, ham = x_ekseni(besinler, cfg, profil)
    y = y_ekseni(p1, p4)

    # Bandı conformal'daki kümeyle aynı mantıkla kuruyorum. Eskiden burada
    # sezgisel bir hesap vardı ("ikinci olasılık ters yöne kaysa ne olur")
    # ama skorla.py conformal kullanıyordu -- iki yol farklı sonuç veriyordu.
    # Tek tanım daha iyi.
    from .conformal import SINIF_Y, esik_yukle

    try:
        esik = esik_yukle()
    except FileNotFoundError:
        esik = 1.0 - guven_esigi  # kalibrasyon yoksa güven eşiğine düş

    P = {1: p1, 2: p2 or 0.0, 3: p3 or 0.0, 4: p4}
    kume = tuple(s for s, olasilik in P.items() if olasilik >= 1.0 - esik)
    if not kume:
        kume = (max(P, key=lambda k: P[k]),)
    y_degerleri = [SINIF_Y[s] for s in kume]

    return NBSSonuc(
        x=x,
        y=y,
        nbs=cfg.w * x + (1.0 - cfg.w) * y,
        nbs_alt=cfg.w * x + (1.0 - cfg.w) * min(y_degerleri),
        nbs_ust=cfg.w * x + (1.0 - cfg.w) * max(y_degerleri),
        guven=guven,
        ham_nrf=ham,
        profil=profil,
        durum="tamam" if len(kume) == 1 else "aralikli",
    )
