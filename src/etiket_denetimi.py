"""OFF'un NOVA etiketlerinde tutarsizlik olcumu.

SORU
    Model ile etiket ayristiginda hangisi hakli?

YONTEM -- BAGIMSIZ HAKEM
    Modelin kendi kendini hakli cikarmasini engellemek icin, ayrisma
    noktalari MODELE SORULMUYOR. NOVA'nin kendi TANIMINDAN cikan
    kurallara soruluyor (Monteiro ve ark., 2019).

    Kurallar iki kaynaktan besleniyor, ikisi de model girdisi DEGIL:
      - additives_n : ozellik olarak yasakli (NOVA 4 tanimini sizdirir),
                      tam da bu yuzden bagimsiz hakem olarak kullanilabilir
      - bilesim     : saf yag / saf seker / saf tuz tanim geregi NOVA 2

    Kural yalnizca TANIMSAL CELISKI oldugunda ates ediyor. "Bence bu
    urun NOVA 3 olmali" gibi yorum yok; "NOVA 1'in tanimi katki maddesi
    icermez, bu urunde 5 katki maddesi var" gibi celiskiler var.

NE KANITLAR, NE KANITLAMAZ
    Kural ates ederse: etiket kendi tanimiyla celisiyor. Bu guclu kanit.
    Kural ates etmezse: etiket dogru DEMEK DEGIL -- sadece bu kurallarla
    yakalanamiyor. Yani olculen oran bir ALT SINIRDIR.

Kullanim:
    .venv/Scripts/python.exe -m src.etiket_denetimi
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
VERI = ROOT / "data" / "processed" / "egitim_skorlu.parquet"
RAPOR = ROOT / "reports" / "etiket_denetimi.json"


@dataclass(frozen=True)
class Kural:
    ad: str
    dayanak: str
    aciklama: str


KURALLAR = (
    Kural(
        "K1_islenmemis_katki",
        "NOVA 1: islenmemis veya minimal islenmis gidalar; hicbir madde EKLENMEZ",
        "NOVA 1 etiketli ama katki maddesi iceren urun",
    ),
    Kural(
        "K2_saf_yag",
        "NOVA 2: gidalardan cikarilan maddeler -- yaglar",
        "Bilesim saf yag (>=90 g yag, ~0 protein, ~0 karbonhidrat) ama etiket 2 degil",
    ),
    Kural(
        "K3_saf_seker",
        "NOVA 2: gidalardan cikarilan maddeler -- sekerler",
        "Bilesim saf seker (>=95 g seker, ~0 yag, ~0 protein) ama etiket 2 degil",
    ),
    Kural(
        "K4_saf_tuz",
        "NOVA 2: dogadan cikarilan maddeler -- tuz",
        "Bilesim saf tuz (>=35 g sodyum) ama etiket 2 degil",
    ),
    Kural(
        "K5_ultra_katkisiz",
        "NOVA 4: kozmetik katki iceren endustriyel formulasyonlar",
        "NOVA 4 etiketli ama hic katki maddesi yok VE bilesimi saf bir bilesen",
    ),
)


def kurallari_uygula(df: pd.DataFrame) -> pd.DataFrame:
    """Her kural icin boolean kolon uretir. True = tanimsal celiski."""
    k = pd.DataFrame(index=df.index)
    nova = df["nova_group"]
    kat = df["additives_n"]

    saf_yag = (
        (df["fat_100g"] >= 90)
        & (df["proteins_100g"] <= 1)
        & (df["carbohydrates_100g"] <= 1)
    )
    saf_seker = (
        (df["sugars_100g"] >= 95) & (df["fat_100g"] <= 1) & (df["proteins_100g"] <= 1)
    )
    saf_tuz = df["sodium_100g"] >= 35

    k["K1_islenmemis_katki"] = (nova == 1) & (kat > 0)
    k["K2_saf_yag"] = saf_yag & (nova != 2)
    k["K3_saf_seker"] = saf_seker & (nova != 2)
    k["K4_saf_tuz"] = saf_tuz & (nova != 2)
    k["K5_ultra_katkisiz"] = (
        (nova == 4) & (kat == 0) & (saf_yag | saf_seker | saf_tuz)
    )
    return k


def main() -> None:
    df = pd.read_parquet(VERI)
    kat_var = df["additives_n"].notna()
    print(f"etiketli kume        : {len(df):,}")
    print(f"additives_n dolu olan: {kat_var.sum():,} (%{kat_var.mean() * 100:.1f})")
    print("  K1 ve K5 yalnizca bu alt kumede degerlendirilebilir\n")

    K = kurallari_uygula(df)
    celiskili = K.any(axis=1)

    print("=" * 66)
    print("TANIMSAL CELISKILER")
    print("=" * 66)
    print(f"{'kural':<24}{'ates eden':>11}{'oran':>9}")
    print("-" * 46)
    for kural in KURALLAR:
        n = int(K[kural.ad].sum())
        payda = kat_var.sum() if kural.ad in ("K1_islenmemis_katki", "K5_ultra_katkisiz") else len(df)
        print(f"{kural.ad:<24}{n:>11,}{n / payda * 100:>8.2f}%")
    print("-" * 46)
    print(f"{'en az bir kural':<24}{int(celiskili.sum()):>11,}{celiskili.mean() * 100:>8.2f}%")

    # ── Model ile etiketin ayristigi yerler ─────────────────────────────
    tahmin = df[["p1", "p2", "p3", "p4"]].values.argmax(axis=1) + 1
    df = df.assign(tahmin=tahmin)
    ayrisma = df["tahmin"] != df["nova_group"]

    print("\n" + "=" * 66)
    print("MODEL-ETIKET AYRISMASI")
    print("=" * 66)
    print(f"ayrisma          : {ayrisma.sum():,}  (%{ayrisma.mean() * 100:.2f})")
    print(f"uyum             : {(~ayrisma).sum():,}  (%{(~ayrisma).mean() * 100:.2f})")

    print("\nAyrisma noktalarinda tanimsal celiski var mi?")
    a_cel = celiskili[ayrisma].mean()
    u_cel = celiskili[~ayrisma].mean()
    print(f"  ayrisanlarda celiski orani : %{a_cel * 100:.2f}")
    print(f"  uyusanlarda celiski orani  : %{u_cel * 100:.2f}")
    print(f"  kat farki                  : {a_cel / u_cel:.1f}x" if u_cel else "")
    print(
        "\n  Ayrismalarda celiski orani belirgin yuksekse, ayrismalarin bir\n"
        "  kismi modelin degil ETIKETIN hatasidir."
    )

    # ── Ornekler ────────────────────────────────────────────────────────
    print("\n" + "=" * 66)
    print("ORNEKLER -- kural ateslemis, model etiketle ayrismis")
    print("=" * 66)
    for kural in KURALLAR:
        alt = df[K[kural.ad] & ayrisma]
        if alt.empty:
            continue
        print(f"\n{kural.ad}  ({len(alt):,} urun)")
        print(f"  dayanak: {kural.dayanak}")
        for _, r in alt.head(4).iterrows():
            ad = str(r["product_name"])[:40]
            print(
                f"    {ad:<42} etiket={int(r['nova_group'])} "
                f"model={int(r['tahmin'])} katki={r['additives_n']}"
            )

    RAPOR.parent.mkdir(parents=True, exist_ok=True)
    with open(RAPOR, "w", encoding="utf-8") as f:
        json.dump(
            {
                "n": len(df),
                "additives_dolu": int(kat_var.sum()),
                "kural_ateslemeleri": {k.ad: int(K[k.ad].sum()) for k in KURALLAR},
                "en_az_bir_kural": int(celiskili.sum()),
                "en_az_bir_kural_oran": float(celiskili.mean()),
                "model_etiket_ayrismasi": float(ayrisma.mean()),
                "celiski_ayrisanlarda": float(a_cel),
                "celiski_uyusanlarda": float(u_cel),
                "not": (
                    "Bu oran ALT SINIRDIR. Kurallar yalnizca tanimsal celiskileri "
                    "yakalar; yakalanamayan hatalar da vardir."
                ),
            },
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"\nKaydedildi: {RAPOR.name}")


if __name__ == "__main__":
    main()
