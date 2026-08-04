"""X ekseni gercek urunlerde nasil davraniyor, ona bakiyorum.

  1. Taninan urunler makul yerlere dusuyor mu?
  2. X, NOVA gruplari boyunca nasil davraniyor?
  3. Referans secimi (TUBER vs ABD DV) skorlari ne kadar kaydiriyor?

Kullanim:
    .venv/Scripts/python.exe -m src.x_rapor
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import NBSConfig
from .nbs import x_ekseni_df

ROOT = Path(__file__).resolve().parent.parent
VERI = ROOT / "data" / "processed" / "egitim.parquet"

PROBLAR = [
    ("kola", "%coca%cola%"),
    ("zeytinyagi", "%olive oil%"),
    ("mercimek", "%lentil%"),
    ("protein bar", "%protein bar%"),
    ("yulaf ezmesi", "%rolled oats%"),
    ("beyaz ekmek", "%white bread%"),
    ("ton baligi", "%tuna%"),
    ("cikolata", "%milk chocolate%"),
]


def baslik(s: str) -> None:
    print(f"\n{'=' * 66}\n{s}\n{'=' * 66}")


def main() -> None:
    df = pd.read_parquet(VERI)
    cfg_tr = NBSConfig(cinsiyet="erkek", protein_temeli="turkiye_diyeti")
    cfg_us = NBSConfig(cinsiyet="abd_dv")

    df["x_tuber"], df["ham_tuber"] = x_ekseni_df(df, cfg_tr)
    df["x_abd"], _ = x_ekseni_df(df, cfg_us)

    baslik("1. Taninan urunler")
    print(f"{'urun':<14}{'X (TUBER)':>11}{'X (ABD)':>10}{'NOVA':>6}  ad")
    print("-" * 78)
    for ad, kalip in PROBLAR:
        alt = df[df["product_name"].str.lower().str.contains(
            kalip.strip("%").replace("%", ".*"), na=False, regex=True)]
        alt = alt[alt["x_tuber"].notna()]
        if alt.empty:
            print(f"{ad:<14}{'-':>11}{'-':>10}{'-':>6}  (eslesme yok)")
            continue
        r = alt.iloc[0]
        print(
            f"{ad:<14}{r['x_tuber']:>11.1f}{r['x_abd']:>10.1f}"
            f"{int(r['nova_group']):>6}  {str(r['product_name'])[:34]}"
        )

    baslik("2. X'in NOVA gruplarina gore dagilimi")
    ozet = df.groupby("nova_group")["x_tuber"].agg(["count", "median", "mean", "std"])
    print(f"{'NOVA':<7}{'n':>10}{'ortanca':>10}{'ort':>9}{'std':>8}")
    print("-" * 44)
    for g, r in ozet.iterrows():
        print(
            f"{int(g):<7}{int(r['count']):>10,}{r['median']:>10.1f}"
            f"{r['mean']:>9.1f}{r['std']:>8.1f}"
        )
    monoton = ozet["median"].is_monotonic_decreasing
    print(f"\nmonotonik dusus: {'EVET' if monoton else 'HAYIR'}")

    baslik("3. Referans secimi ne kadar kaydiriyor?")
    fark = (df["x_tuber"] - df["x_abd"]).dropna()
    print(f"  ortalama fark : {fark.mean():+.2f} puan")
    print(f"  ortanca fark  : {fark.median():+.2f} puan")
    print(f"  std           : {fark.std():.2f}")
    print(f"  en buyuk artis: {fark.max():+.2f}")
    print(f"  en buyuk dusus: {fark.min():+.2f}")
    korelasyon = df[["x_tuber", "x_abd"]].corr().iloc[0, 1]
    print(f"  korelasyon    : {korelasyon:.4f}")

    baslik("4. Dagilim sagligi")
    x = df["x_tuber"].dropna()
    print(f"  skorlanan urun: {len(x):,} / {len(df):,}")
    for q in (1, 5, 25, 50, 75, 95, 99):
        print(f"  %{q:<3} persentil : {x.quantile(q / 100):6.1f}")
    print(f"  0 alan  : {(x == 0).sum():,}")
    print(f"  100 alan: {(x == 100).sum():,}")


if __name__ == "__main__":
    main()
