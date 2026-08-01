"""Ozellik kayit defteri -- neyin modele girebilecegi buradan belli.

HEDEF DEGISTI, SIZINTI DA YER DEGISTIRDI
    Onceki kurulumda hedef NBS'ydi ve NBS besin degerlerinden hesaplaniyordu;
    bu yuzden besinler (ve onlarin oranlari) hedefi cebirsel olarak yeniden
    kuruyordu. Simdi hedef NOVA -- insan tarafindan atanmis, formulden
    turetilmemis bir etiket. Besin degerleri artik guvenli girdi.

    Ama yeni bir risk var: NOVA'nin TANIMINI kodlayan alanlar.
    NOVA 4'un tanimi katki maddesi iceriyor. `additives_n` bu yuzden
    ozellik olarak kullanilamaz -- hedefin tanimini modele sizdirir.
    Bagimsiz dogrulama sinyali olarak saklanir (etiketsiz uruende model
    NOVA 4 dediyse ve katki maddesi varsa, teyit elde edilmis olur).

KAYIT DEFTERI ZORUNLU
    Yeni bir ozellik eklemek = buraya satir eklemek. Kayitli olmayan
    ozellik model girdisine giremez; tests/test_leakage.py bunu kontrol eder.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import pandas as pd


class Rol(Enum):
    """Bir kolonun modele gore konumu."""

    GIRDI = "girdi"
    """Model girdisi olabilir. Hedefle cebirsel bagi yok."""

    HEDEF = "hedef"
    """Tahmin edilen sey."""

    SIZINTI = "sizinti"
    """Hedefin tanimini kodluyor. Girdi olarak YASAK."""

    DOGRULAMA = "dogrulama"
    """Bagimsiz teyit sinyali. Egitimde kullanilmaz, degerlendirmede kullanilir."""

    KIYAS = "kiyas"
    """Baska bir skorlama sistemi. Yakinsak gecerlilik icin, girdi degil."""

    KIMLIK = "kimlik"
    """Urun kimligi/baglami. Modelleme disi."""


@dataclass(frozen=True)
class Ozellik:
    ad: str
    rol: Rol
    aciklama: str


KAYIT: tuple[Ozellik, ...] = (
    # ── Hedef ────────────────────────────────────────────────────────────
    Ozellik("nova_group", Rol.HEDEF, "NOVA 1-4, insan tarafindan atanmis"),

    # ── Ham besin degerleri: guvenli girdi ───────────────────────────────
    Ozellik("energy-kcal_100g", Rol.GIRDI, "enerji"),
    Ozellik("proteins_100g", Rol.GIRDI, "protein"),
    Ozellik("fat_100g", Rol.GIRDI, "toplam yag"),
    Ozellik("saturated-fat_100g", Rol.GIRDI, "doymus yag"),
    Ozellik("carbohydrates_100g", Rol.GIRDI, "karbonhidrat"),
    Ozellik("sugars_100g", Rol.GIRDI, "seker (toplam)"),
    Ozellik("fiber_100g", Rol.GIRDI, "lif"),
    Ozellik("salt_100g", Rol.GIRDI, "tuz"),
    Ozellik("sodium_100g", Rol.GIRDI, "sodyum"),
    Ozellik("fruits-vegetables-legumes_100g", Rol.GIRDI, "meyve-sebze-baklagil orani"),

    # ── Mikro besinler: guvenli girdi, doluluk %50-60 ────────────────────
    Ozellik("vitamin-a_100g", Rol.GIRDI, "A vitamini"),
    Ozellik("vitamin-c_100g", Rol.GIRDI, "C vitamini"),
    Ozellik("vitamin-d_100g", Rol.GIRDI, "D vitamini"),
    Ozellik("vitamin-b12_100g", Rol.GIRDI, "B12 vitamini"),
    Ozellik("calcium_100g", Rol.GIRDI, "kalsiyum"),
    Ozellik("iron_100g", Rol.GIRDI, "demir"),
    Ozellik("potassium_100g", Rol.GIRDI, "potasyum"),
    Ozellik("magnesium_100g", Rol.GIRDI, "magnezyum"),
    Ozellik("zinc_100g", Rol.GIRDI, "cinko"),

    # ── Turetilmis oranlar: guvenli girdi ────────────────────────────────
    # Ham besinlerden hesaplaniyor, NOVA tanimiyla iliskisi yok.
    Ozellik("protein_per_kcal", Rol.GIRDI, "protein / enerji"),
    Ozellik("fiber_per_kcal", Rol.GIRDI, "lif / enerji"),
    Ozellik("fiber_to_carb", Rol.GIRDI, "lif / karbonhidrat"),
    Ozellik("sugar_to_fiber", Rol.GIRDI, "seker / lif"),
    Ozellik("protein_to_fat", Rol.GIRDI, "protein / yag"),
    Ozellik("satfat_share", Rol.GIRDI, "doymus yag / toplam yag"),
    Ozellik("protein_share", Rol.GIRDI, "protein / toplam makro"),
    Ozellik("sodium_per_kcal", Rol.GIRDI, "sodyum / enerji"),

    # ── SIZINTI: hedefin tanimini kodluyor ───────────────────────────────
    Ozellik(
        "additives_n",
        Rol.SIZINTI,
        "katki maddesi sayisi -- NOVA 4 tanimi katki maddesi iceriyor. "
        "Girdi olarak yasak; DOGRULAMA olarak kullanilir.",
    ),
    Ozellik(
        "ingredients_text",
        Rol.SIZINTI,
        "icerik listesi -- NOVA siniflandirmasi elle bu listeye bakilarak "
        "yapiliyor. Etiketi ureten bilginin kendisi.",
    ),

    # ── KIYAS: baska skorlama sistemleri ─────────────────────────────────
    Ozellik("nutriscore_score", Rol.KIYAS, "yakinsak gecerlilik testi icin"),
    Ozellik("nutriscore_grade", Rol.KIYAS, "yakinsak gecerlilik testi icin"),
    Ozellik("environmental_score_grade", Rol.KIYAS, "cevresel skor, ayri eksen"),

    # ── Kimlik ───────────────────────────────────────────────────────────
    Ozellik("code", Rol.KIMLIK, "barkod -- grup bazli bolmede kullanilir"),
    Ozellik("product_name", Rol.KIMLIK, "urun adi"),
    Ozellik("brands", Rol.KIMLIK, "marka -- grup bazli bolmede kullanilir"),
    Ozellik("categories_en", Rol.KIMLIK, "kategori; mutfak bileseni teyidinde kullanilabilir"),
    Ozellik("countries_en", Rol.KIMLIK, "ulke"),
    Ozellik("last_modified_datetime", Rol.KIMLIK, "son guncelleme"),
)

KAYIT_INDEX: dict[str, Ozellik] = {o.ad: o for o in KAYIT}


def rolce(rol: Rol) -> tuple[str, ...]:
    return tuple(o.ad for o in KAYIT if o.rol is rol)


MODEL_GIRDILERI: tuple[str, ...] = rolce(Rol.GIRDI)


# ─────────────────────────────────────────────────────────────────────────
# Turetilmis ozelliklerin uretimi
#
# Kirpma sinirlari biyolojiden geliyor, keyfi degil:
#   protein/kcal <= 1.0   1 g protein ~ 4 kcal, oran 1'i asamaz
#   lif/karbonhidrat <= 1 lif karbonhidratin alt turu
#   protein_share <= 1.0  saf protein siniri
# ─────────────────────────────────────────────────────────────────────────

EPS = 1e-6


def turetilmis_ekle(df: pd.DataFrame) -> pd.DataFrame:
    """Oran ozelliklerini ekler. Ham kolonlar korunur."""
    out = df.copy()
    e = out["energy-kcal_100g"]
    p = out["proteins_100g"]
    f = out["fat_100g"]
    c = out["carbohydrates_100g"]
    li = out["fiber_100g"]
    s = out["sugars_100g"]
    na = out["sodium_100g"]
    sf = out["saturated-fat_100g"]

    out["protein_per_kcal"] = (p / (e + EPS)).clip(0, 1.0)
    out["fiber_per_kcal"] = (li / (e + EPS)).clip(0, 1.0)
    out["fiber_to_carb"] = (li / (c + EPS)).clip(0, 1.0)
    out["sugar_to_fiber"] = (s / (li + EPS)).clip(0, 100.0)
    out["protein_to_fat"] = (p / (f + EPS)).clip(0, 100.0)
    out["satfat_share"] = (sf / (f + EPS)).clip(0, 1.0)
    out["protein_share"] = (p / (p + f + c + EPS)).clip(0, 1.0)
    out["sodium_per_kcal"] = (na / (e + EPS)).clip(0, 1.0)
    return out


def model_matrisi(df: pd.DataFrame) -> pd.DataFrame:
    """Modele verilecek kolonlari secer.

    Yalnizca Rol.GIRDI kayitli kolonlar gecer. Bu fonksiyon disinda
    modele veri besleyen bir yol olmamali.
    """
    var = [c for c in MODEL_GIRDILERI if c in df.columns]
    return df[var].copy()
