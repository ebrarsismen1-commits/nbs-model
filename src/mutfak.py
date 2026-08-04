"""Mutfak bilesenleri icin ayri olcek (MBS).

Ana olcek 100 gram uzerinden. Ama zeytinyagi 100 gram tuketilmiyor, kasikla
kullaniliyor. Ana olcekte X ortancasi 34,5 cikiyordu -- yani "zeytinyagi
kotu" demis oluyorduk. Savunulamaz.

PAHO bu bilesenleri modelden tamamen disliyor. Ben dislamak yerine kendi
icinde karsilastiriyorum: zeytinyagi palm yagiyla, tereyagi margarinle.

Dort alt tipe baktim, sadece birinde gercek bir kalite ekseni var:

  yag    doymus yag orani. Olctugumde cok guzel ayrisiyor:
         kanola 0,074 · ayicicek 0,110 · zeytinyagi 0,145
         palm 0,493 · tereyag 0,688 · hindistan cevizi 0,920
         WHO doymus yagin sinirlanmasini oneriyor, TUBER "mumkun oldugunca
         az" diyor.

  seker  ayirt edici bir sey yok. Lif ortancasi 0,00 g, urunlerin sadece
         %9'unda 1 g'dan fazla lif var. WHO zaten serbest sekerleri esdeger
         sayiyor -- bal da sofra sekeri de. Duz skor veriyorum ve nedenini
         yaziyorum, uydurma ayrim yapmaktan iyi.

  tuz    sodyumdan baska eksen yok, iyot verisi OFF'ta bos. Duz skor.

  diger  sirke, nisasta, tapyoka. Besinsel ayrim yok. Notr.

MBS ile NBS ayni olcek degil. Zeytinyaginin MBS'si 85 ise "kendi turunun iyi
ornegi" demek, "bu gida saglikli" demek degil. Arayuzde bunu ayirmak lazim.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import pandas as pd

AltTip = Literal["yag", "seker", "tuz", "diger"]

# Alt tip esikleri -- bilesimden belirleniyor, kategori metninden degil.
# Kategori metni (categories_en) %55 dolu ve cok dilli; bilesim guvenilir.
YAG_ESIGI = 50.0      # g yag / 100 g
SEKER_ESIGI = 50.0    # g seker / 100 g
TUZ_ESIGI = 5.0       # g sodyum / 100 g

# Duz skorlar. Ayirt edici eksen olmadigi icin sabit; sayilar keyfi degil,
# kategorinin beslenme kilavuzlarindaki konumunu yansitiyor.
SEKER_SKORU = 15.0    # WHO: serbest sekerler sinirlanmali, hepsi esdeger
TUZ_SKORU = 20.0      # TUBER: sodyum 2 g/gun; saf tuz bunu tek kasikta asar
DIGER_SKORU = 50.0    # notr -- ne tesvik ne caydirma


@dataclass(frozen=True)
class MBSSonuc:
    mbs: float | None
    alt_tip: AltTip
    aciklama: str


def alt_tip_belirle(fat: float, sugars: float, sodium: float) -> AltTip:
    """Baskin bilesene gore alt tip. Sira onemli: yag > seker > tuz."""
    if fat > YAG_ESIGI:
        return "yag"
    if sugars > SEKER_ESIGI:
        return "seker"
    if sodium > TUZ_ESIGI:
        return "tuz"
    return "diger"


def yag_skoru(doymus: float, toplam_yag: float) -> float:
    """Doymus yag orani dusuk = iyi.

    MBS = 100 x (1 - doymus/toplam)

    Zeytinyagi 0,145 -> 85,5 · tereyag 0,688 -> 31,2
    hindistan cevizi 0,920 -> 8,0 · kanola 0,074 -> 92,6
    """
    if toplam_yag <= 0:
        return DIGER_SKORU
    oran = min(max(doymus / toplam_yag, 0.0), 1.0)
    return 100.0 * (1.0 - oran)


def mbs_hesapla(
    fat: float | None,
    doymus: float | None,
    sugars: float | None,
    sodium: float | None,
) -> MBSSonuc:
    if fat is None or doymus is None or sugars is None or sodium is None:
        return MBSSonuc(None, "diger", "eksik veri")

    tip = alt_tip_belirle(fat, sugars, sodium)
    if tip == "yag":
        return MBSSonuc(
            yag_skoru(doymus, fat),
            tip,
            "doymus yag orani dusuk olan yaglar tercih edilir",
        )
    if tip == "seker":
        return MBSSonuc(
            SEKER_SKORU,
            tip,
            "tum serbest sekerler esdeger sayilir; miktar belirleyici",
        )
    if tip == "tuz":
        return MBSSonuc(TUZ_SKORU, tip, "miktar belirleyici")
    return MBSSonuc(DIGER_SKORU, tip, "besinsel ayrim yok")


def mbs_df(df: pd.DataFrame) -> pd.DataFrame:
    """Vektorel MBS. `mbs` ve `alt_tip` kolonlarini doner."""
    fat = df["fat_100g"]
    doymus = df["saturated-fat_100g"]
    sug = df["sugars_100g"]
    na = df["sodium_100g"]

    tip = pd.Series("diger", index=df.index, dtype="object")
    tip[na > TUZ_ESIGI] = "tuz"
    tip[sug > SEKER_ESIGI] = "seker"
    tip[fat > YAG_ESIGI] = "yag"

    oran = (doymus / fat.where(fat > 0)).clip(0, 1)
    mbs = pd.Series(DIGER_SKORU, index=df.index, dtype="float64")
    mbs[tip == "seker"] = SEKER_SKORU
    mbs[tip == "tuz"] = TUZ_SKORU
    mbs[tip == "yag"] = 100.0 * (1.0 - oran[tip == "yag"])

    eksik = fat.isna() | doymus.isna() | sug.isna() | na.isna()
    mbs[eksik] = pd.NA
    return pd.DataFrame({"mbs": mbs, "alt_tip": tip})


def main() -> None:
    from pathlib import Path

    ISLENMIS = Path(__file__).resolve().parent.parent / "data" / "processed"
    parcalar = [
        pd.read_parquet(ISLENMIS / f"{ad}_skorlu.parquet")
        for ad in ("egitim", "etiketsiz")
    ]
    m = pd.concat(parcalar, ignore_index=True)
    m = m[m["durum"] == "mutfak_bileseni"].copy()
    m[["mbs", "alt_tip"]] = mbs_df(m)

    print(f"mutfak bileseni: {len(m):,}\n")
    print(f"{'alt tip':<10}{'n':>9}{'ortanca MBS':>14}")
    print("-" * 33)
    for t, alt in m.groupby("alt_tip"):
        print(f"{t:<10}{len(alt):>9,}{alt['mbs'].median():>14.1f}")

    print("\nbilinen yaglar:")
    for ad, k in [
        ("kanola", "colza"), ("ayciceg", "tournesol"), ("zeytinyagi", "olive"),
        ("palm", "palm"), ("tereyag", "beurre"), ("hindistan cevizi", "coco"),
    ]:
        s = m[m["product_name"].str.lower().str.contains(k, na=False)]
        s = s[s["alt_tip"] == "yag"]
        if len(s) > 5:
            print(f"  {ad:<18}n={len(s):>5,}  MBS={s['mbs'].median():5.1f}")

    yol = ISLENMIS / "mutfak_skorlu.parquet"
    m.to_parquet(yol, index=False)
    print(f"\nKaydedildi: {yol.name}  ({m['mbs'].notna().sum():,} skorlu)")


if __name__ == "__main__":
    main()
