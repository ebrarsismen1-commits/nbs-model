"""Ucunu birlestiriyor: model -> Y, formul -> X, ikisi -> NBS.

    besinler --> [NOVA siniflandirici] --> p1..p4 --> Y
        |                                             |
        +---------> [NRF + TUBER] --> X --------------+
                                                      v
                                            NBS = w*X + (1-w)*Y

Model sadece NOVA tahmin ediyor. NBS hesaplaniyor, tahmin edilmiyor.

Kullanim:
    .venv/Scripts/python.exe -m src.skorla
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import BIRINCIL, y_ekseni
from .conformal import bant_uret
from .model import olasilik_uret
from .nbs import x_ekseni_df

ROOT = Path(__file__).resolve().parent.parent
ISLENMIS = ROOT / "data" / "processed"

MUTFAK_ESIGI = 0.5

PROBLAR = [
    ("yulaf ezmesi", "rolled oats"),
    ("mercimek", "lentil"),
    ("ton baligi", "tuna"),
    ("zeytinyagi", "olive oil"),
    ("protein bar", "protein bar"),
    ("beyaz ekmek", "white bread"),
    ("cikolata", "milk chocolate"),
    ("kola", "coca-cola"),
]


def baslik(s: str) -> None:
    print(f"\n{'=' * 68}\n{s}\n{'=' * 68}")


def skorla(df: pd.DataFrame, cfg=BIRINCIL, profil: str = "makro") -> pd.DataFrame:
    """NBS'yi hesaplar. Skorlanamayan urunler NaN + durum alir."""
    out = df.copy()
    P = olasilik_uret(out)
    out = pd.concat([out, P], axis=1)

    out["X"], out["ham_nrf"] = x_ekseni_df(out, cfg, profil)
    out["Y"] = y_ekseni(out["p1"], out["p4"])
    out["NBS"] = cfg.w * out["X"] + (1 - cfg.w) * out["Y"]

    out["guven"] = out[["p1", "p2", "p3", "p4"]].max(axis=1)

    # KALIBRE belirsizlik bandi (conformal prediction).
    # Onceki surumde bant sezgiseldi: "ikinci en olasi sinif tam tersine
    # kayarsa ne olur". Makuldu ama hicbir sey garanti etmiyordu ve HER
    # urune bant veriyordu (ortanca 6,1 puan) -- yani gurultu uretiyordu.
    #
    # Simdi bant tahmin kumesinden geliyor. Kume tek sinifliysa bant SIFIR:
    # model o urunde %90 garantiyle emin. Urunlerin %82,3'u boyle.
    #
    # X'te belirsizlik yok -- besin verisinden hesaplaniyor, model karismiyor.
    alt, ust, kume_boyutu = bant_uret(out, cfg.w)
    out["NBS_alt"] = alt
    out["NBS_ust"] = ust
    out["kume_boyutu"] = kume_boyutu
    out["bant"] = out["NBS_ust"] - out["NBS_alt"]

    # Mutfak bilesenleri ana olcege girmez (docs/decisions.md adim 2)
    mutfak = out["p2"] >= MUTFAK_ESIGI

    # SKOR BASTIRILMAZ. Tahmin kumesi birden fazla sinif iceriyorsa durum
    # "aralikli" olur ve bant tasinir; sayi yine uretilir.
    out["durum"] = "tamam"
    out.loc[out["kume_boyutu"] > 1, "durum"] = "aralikli"
    out.loc[out["X"].isna(), "durum"] = "eksik_veri"
    out.loc[mutfak, "durum"] = "mutfak_bileseni"
    out.loc[out["durum"].isin(["eksik_veri", "mutfak_bileseni"]), "NBS"] = pd.NA
    return out


def main() -> None:
    print("[1] Etiketli kume skorlaniyor...")
    df = skorla(pd.read_parquet(ISLENMIS / "egitim.parquet"))
    print(f"    {len(df):,} urun")

    baslik("1. Taninan urunler")
    print(f"{'urun':<14}{'X':>7}{'Y':>7}{'NBS':>7}{'NOVA':>6}{'durum':>18}")
    print("-" * 68)
    for ad, kalip in PROBLAR:
        alt = df[df["product_name"].str.lower().str.contains(kalip, na=False, regex=False)]
        alt = alt[alt["durum"] == "tamam"]
        if alt.empty:
            print(f"{ad:<14}{'-':>7}{'-':>7}{'-':>7}{'-':>6}{'eslesme yok':>18}")
            continue
        r = alt.iloc[0]
        print(
            f"{ad:<14}{r['X']:>7.1f}{r['Y']:>7.1f}{r['NBS']:>7.1f}"
            f"{int(r['nova_group']):>6}{r['durum']:>18}"
        )

    baslik("2. NBS'nin NOVA gruplarina gore dagilimi")
    ok = df[df["durum"] == "tamam"]
    ozet = ok.groupby("nova_group")[["X", "Y", "NBS"]].median()
    print(f"{'NOVA':<7}{'n':>9}{'X':>8}{'Y':>8}{'NBS':>8}")
    print("-" * 40)
    for g, r in ozet.iterrows():
        n = (ok["nova_group"] == g).sum()
        not_ = "  <- artik, temsili degil" if int(g) == 2 else ""
        print(f"{int(g):<7}{n:>9,}{r['X']:>8.1f}{r['Y']:>8.1f}{r['NBS']:>8.1f}{not_}")

    # NOVA 2 ana olcege ait degil (docs/decisions.md adim 2). Yonlendirmeden
    # kacan bir avuc urun burada kaliyor; monotoniklik onlarla olculmez.
    ana = ozet.drop(index=2, errors="ignore")["NBS"]
    print(f"\nana olcek (NOVA 1-3-4): {' > '.join(f'{v:.1f}' for v in ana)}")
    print(f"monotonik dusus: {'EVET' if ana.is_monotonic_decreasing else 'HAYIR'}")
    print(
        "\nDIKKAT: NBS'nin NOVA boyunca dusmesi zayif bir gecerlilik kaniti --\n"
        "Y zaten p1 ve p4'ten turuyor, yani bir kismi tanim geregi dogru.\n"
        "Asil kanit X'in monotonikligi (X sutunu), cunku X modeli hic gormez."
    )
    xana = ozet.drop(index=2, errors="ignore")["X"]
    print(f"X (NOVA 1-3-4): {' > '.join(f'{v:.1f}' for v in xana)} -> "
          f"{'monotonik' if xana.is_monotonic_decreasing else 'DEGIL'}")

    baslik("3. Durum dagilimi")
    for d, n in df["durum"].value_counts().items():
        print(f"  {d:<20}{n:>9,}  (%{n / len(df) * 100:.2f})")
    skorlu = df["NBS"].notna().sum()
    print(f"\n  SKOR ALAN (tamam + aralikli): {skorlu:,}  (%{skorlu / len(df) * 100:.1f})")
    ar = df[df["durum"] == "aralikli"]
    if len(ar):
        print(f"  aralikli olanlarda bant ortancasi: {ar['bant'].median():.1f} puan")
    print(f"  tam sayi alan (bant sifir)  : {(df['bant'] == 0).sum():,}")

    baslik("4. Yakinsak gecerlilik -- Nutri-Score ile")
    alt = ok.dropna(subset=["nutriscore_score", "NBS"])
    if len(alt) > 100:
        # Nutri-Score'da DUSUK puan IYI; NBS'de yuksek iyi -> negatif beklenir
        kor = alt["NBS"].corr(alt["nutriscore_score"], method="spearman")
        print(f"  Spearman (NBS ~ Nutri-Score): {kor:+.4f}   n={len(alt):,}")
        print("  beklenti: negatif ve ORTA siddette")
        print("  cok yuksekse yeni bir sey eklenmemis; cok dusukse bir yerde hata var")

    baslik("5. Etiketsiz kume -- modelin actigi alan")
    ets = skorla(pd.read_parquet(ISLENMIS / "etiketsiz.parquet"))
    ok2 = ets[ets["NBS"].notna()]
    print(f"  etiketsiz urun     : {len(ets):,}")
    print(f"  skor alan          : {len(ok2):,}  (%{len(ok2) / len(ets) * 100:.1f})")
    print(f"    kesin            : {(ets['durum'] == 'tamam').sum():,}")
    print(f"    aralikli         : {(ets['durum'] == 'aralikli').sum():,}")
    print(f"  mutfak bileseni    : {(ets['durum'] == 'mutfak_bileseni').sum():,}")
    print(f"  NBS ortancasi      : {ok2['NBS'].median():.1f}")
    print(f"\n  TOPLAM SKORLANAN   : {df['NBS'].notna().sum() + len(ok2):,} urun")

    for ad, veri in (("egitim", df), ("etiketsiz", ets)):
        yol = ISLENMIS / f"{ad}_skorlu.parquet"
        veri.to_parquet(yol, index=False)
    print(f"\n[2] Kaydedildi: egitim_skorlu.parquet · etiketsiz_skorlu.parquet")


if __name__ == "__main__":
    main()
