"""Modellenebilir kumeyi hazirlar ve bolmeleri dondurur.

    products.parquet  (4.535.553)
        -> biyolojik gecerlilik + NOVA etiketi + makro tamlik
        -> turetilmis oranlar
        -> marka bazli train/val/test
        -> data/processed/

NEDEN MARKA BAZLI BOLME
    Ayni markanin urunleri birbirinin neredeyse kopyasi ("Ulker Cikolatali
    Gofret 36g" ve "... 40g"). Rastgele bolmede biri egitime, otekisi teste
    duser; model ezberler, test skoru sisirilir. Grup bazli bolme bunu
    engeller. Bu fikir onceki calismadan (makegroupsplit.py) tasinmistir.

    Duzeltme: onceki surumde markasiz urunlerin hepsi "UNKNOWN_GROUP"
    adli tek gruba dusuyordu -- yuz binlerce urun tek bolmeye gidiyordu.
    Burada markasiz her urun kendi grubudur (barkoduyla).

Kullanim:
    .venv/Scripts/python.exe -m src.dataset
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from .features import turetilmis_ekle

ROOT = Path(__file__).resolve().parent.parent
KAYNAK = (ROOT / "data" / "interim" / "products.parquet").as_posix()
HEDEF = ROOT / "data" / "processed"

TOHUM = 42
ORAN = {"train": 0.80, "val": 0.10, "test": 0.10}

MAKRO = (
    "proteins_100g",
    "fat_100g",
    "carbohydrates_100g",
    "sugars_100g",
    "fiber_100g",
    "salt_100g",
    "saturated-fat_100g",
)

# Biyolojik gecerlilik. Veride negatif besin degerleri (protein -4,76) ve
# tamsayi tasma sentinel'leri (9,22e+18 = 2^63) var; bu filtre opsiyonel degil.
#
# Her besinin ust siniri fizikten geliyor:
#   makro besinler   <= 100 g/100g  (100 gramda 100 gramdan fazlasi olamaz)
#   sodyum           <=  40 g/100g  (saf sofra tuzu agirlikca %39,3 sodyum)
#
# SODYUM SINIRI SONRADAN EKLENDI. Ilk surumde unutulmustu ve 58 urun
# sodyum degeri gram yerine MILIGRAM girilmis halde geciyordu
# (Salsa de soja: sodyum 6180, tuz 15,45 -> 15,45/2,5 = 6,18; 6180 = 6,18x1000).
# Sonuc: salt/sodium korelasyonu 0,168 gorunuyordu, oysa gercek deger 0,987.
# tests/test_data.py bu tur bir bosluk tekrar acilirsa kiriliyor.
GECERLI = """
    proteins_100g BETWEEN 0 AND 100 AND fat_100g BETWEEN 0 AND 100
AND carbohydrates_100g BETWEEN 0 AND 100 AND sugars_100g BETWEEN 0 AND 100
AND fiber_100g BETWEEN 0 AND 100 AND salt_100g BETWEEN 0 AND 100
AND "saturated-fat_100g" BETWEEN 0 AND 100
AND sodium_100g BETWEEN 0 AND 40
AND (proteins_100g + fat_100g + carbohydrates_100g) <= 100
"""


def _makro_tam() -> str:
    return " AND ".join(f'"{c}" IS NOT NULL' for c in MAKRO)


def yukle(etiketli: bool = True) -> pd.DataFrame:
    """Modellenebilir kumeyi getirir.

    Args:
        etiketli: True ise NOVA etiketi olanlar (egitim kumesi),
                  False ise etiketi olmayanlar (modelin acacagi alan).
    """
    nova = (
        "nova_group BETWEEN 1 AND 4" if etiketli else "nova_group IS NULL"
    )
    con = duckdb.connect()
    df = con.execute(f"""
        SELECT * FROM '{KAYNAK}'
        WHERE ({_makro_tam()}) AND ({GECERLI}) AND {nova}
    """).df()
    return turetilmis_ekle(df)


def grup_anahtari(df: pd.DataFrame) -> pd.Series:
    """Marka; markasizsa urunun kendi barkodu.

    Markasiz urunleri tek gruba toplamak, hepsini ayni bolmeye iter.
    Her biri kendi grubu olursa bolme dengesi korunur.
    """
    marka = df["brands"].astype("string").str.strip().str.lower()
    marka = marka.replace("", pd.NA)
    return marka.fillna("__tekil__" + df["code"].astype("string")).astype(str)


def bol(df: pd.DataFrame, tohum: int = TOHUM) -> pd.DataFrame:
    """train/val/test bolmesi ekler. Ayni grup tek bolmede kalir."""
    out = df.copy().reset_index(drop=True)
    gruplar = grup_anahtari(out)
    out["split"] = "atanmadi"

    g1 = GroupShuffleSplit(n_splits=1, test_size=1 - ORAN["train"], random_state=tohum)
    tr, kalan = next(g1.split(out, groups=gruplar))
    out.loc[tr, "split"] = "train"

    pay = ORAN["test"] / (ORAN["val"] + ORAN["test"])
    g2 = GroupShuffleSplit(n_splits=1, test_size=pay, random_state=tohum)
    alt = out.iloc[kalan]
    v_rel, t_rel = next(g2.split(alt, groups=gruplar.iloc[kalan]))
    out.loc[alt.index[v_rel], "split"] = "val"
    out.loc[alt.index[t_rel], "split"] = "test"

    assert (out["split"] == "atanmadi").sum() == 0

    # Grup sizintisi denetimi -- onceki calismadan tasinan kontrol
    tasan = out.groupby(gruplar)["split"].nunique()
    ihlal = tasan[tasan > 1]
    if len(ihlal):
        raise RuntimeError(
            f"GRUP SIZINTISI: {len(ihlal)} grup birden fazla bolmede. "
            f"Ornek: {list(ihlal.index[:5])}"
        )
    return out


def main() -> None:
    HEDEF.mkdir(parents=True, exist_ok=True)

    print("[1] Etiketli kume okunuyor...")
    df = yukle(etiketli=True)
    print(f"    {len(df):,} urun")

    print("[2] Marka bazli bolme...")
    df = bol(df)
    for ad, n in df["split"].value_counts().items():
        print(f"    {ad:<6} {n:>9,}  ({n / len(df) * 100:5.2f}%)")
    print(f"    benzersiz grup: {grup_anahtari(df).nunique():,}")

    print("\n[3] NOVA dagilimi (bolmelere gore)")
    tab = pd.crosstab(df["nova_group"], df["split"], normalize="columns") * 100
    print(tab.round(2).to_string())

    yol = HEDEF / "egitim.parquet"
    df.to_parquet(yol, index=False)
    print(f"\n[4] Kaydedildi: {yol.name}  ({yol.stat().st_size / 1024**2:,.0f} MB)")

    print("\n[5] Etiketsiz kume (modelin acacagi alan)...")
    ets = yukle(etiketli=False)
    yol2 = HEDEF / "etiketsiz.parquet"
    ets.to_parquet(yol2, index=False)
    print(f"    {len(ets):,} urun -> {yol2.name}")


if __name__ == "__main__":
    main()
