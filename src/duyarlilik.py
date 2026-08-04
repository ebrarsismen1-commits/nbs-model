"""Duyarlilik analizi -- referans secimi sonuclari ne kadar degistiriyor?

NEDEN VAR
    "Ikisini de hesapla" kararlarinin karsiligi. Cinsiyet seti ve protein
    temeli secimi keyfi degil ama tek dogrusu da yok; secimin skorlari ne
    kadar kaydirdigini olcmek zorundayiz. Olcmezsek "TUBER kullandik"
    demenin ne anlama geldigi belirsiz kalir.

NE OLCULUYOR
    1. Skor dagilimi   -- her varyantta ortanca ve ceyrekler
    2. Siralama etkisi -- varyantlar arasi Spearman korelasyonu
    3. Yapi gecerliligi -- her varyantta X, NOVA gruplari boyunca
                           monotonik dusuyor mu
    4. En cok kayan urunler -- fark nerede yogunlasiyor

ONEMLI AYRIM
    Y ekseni varyanttan BAGIMSIZ (modelden geliyor). Degisen yalnizca X.
    Bu yuzden hem X hem NBS uzerinden raporlaniyor: X'teki fark gercek
    etkidir, NBS'teki fark w ile seyrelmis halidir.

Kullanim:
    .venv/Scripts/python.exe -m src.duyarlilik
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import TARAMA, BIRINCIL, NBSConfig
from .nbs import x_ekseni_df

ROOT = Path(__file__).resolve().parent.parent
VERI = ROOT / "data" / "processed" / "egitim_skorlu.parquet"
RAPOR = ROOT / "reports" / "duyarlilik.json"


def benzersiz_varyantlar() -> list[NBSConfig]:
    """TARAMA 12 varyant iceriyor ama hepsi X'i farkli etkilemiyor.

    - abd_dv icin protein temeli her zaman 'pri' (TUBER'e ozgu duzeltme
      ABD referansinda yok)
    - hesap_tabani HENUZ UYGULANMADI; hibrit secenegi X'i degistirmiyor

    Bu yuzden gercekte farkli sonuc ureten varyantlar suzuluyor.
    """
    gorulen: dict[str, NBSConfig] = {}
    for cfg in TARAMA:
        temel = "pri" if cfg.cinsiyet == "abd_dv" else cfg.protein_temeli
        anahtar = f"{cfg.cinsiyet}|{temel}"
        gorulen.setdefault(anahtar, cfg)
    return list(gorulen.values())


def etiket(cfg: NBSConfig) -> str:
    temel = "pri" if cfg.cinsiyet == "abd_dv" else cfg.protein_temeli
    kisa = {"turkiye_diyeti": "TR diyeti", "pri": "PRI"}[temel]
    ad = {"erkek": "erkek", "kadin": "kadin", "abd_dv": "ABD DV"}[cfg.cinsiyet]
    return f"{ad} / {kisa}"


def baslik(s: str) -> None:
    print(f"\n{'=' * 70}\n{s}\n{'=' * 70}")


def main() -> None:
    df = pd.read_parquet(VERI)
    varyantlar = benzersiz_varyantlar()
    print(f"veri     : {len(df):,} urun")
    print(f"varyant  : {len(varyantlar)} benzersiz (TARAMA'da {len(TARAMA)} tanim)")
    print("           hesap_tabani henuz uygulanmadi; X'i etkilemiyor")

    skorlar: dict[str, pd.Series] = {}
    nbsler: dict[str, pd.Series] = {}
    for cfg in varyantlar:
        x, _ = x_ekseni_df(df, cfg, "makro")
        skorlar[etiket(cfg)] = x
        nbsler[etiket(cfg)] = cfg.w * x + (1 - cfg.w) * df["Y"]

    X = pd.DataFrame(skorlar)
    N = pd.DataFrame(nbsler)
    birincil = etiket(BIRINCIL)

    # ── 1. Dagilim ──────────────────────────────────────────────────────
    baslik("1. X dagilimi (besin yogunlugu)")
    print(f"{'varyant':<20}{'%25':>8}{'ortanca':>10}{'%75':>8}{'ort':>8}{'std':>8}")
    print("-" * 62)
    for ad in X.columns:
        s = X[ad].dropna()
        isaret = "  <- birincil" if ad == birincil else ""
        print(
            f"{ad:<20}{s.quantile(.25):>8.1f}{s.median():>10.1f}"
            f"{s.quantile(.75):>8.1f}{s.mean():>8.1f}{s.std():>8.1f}{isaret}"
        )

    # ── 2. Siralama ─────────────────────────────────────────────────────
    baslik("2. Siralama etkisi -- birincil varyantla Spearman korelasyonu")
    print(f"{'varyant':<20}{'X korelasyon':>15}{'NBS korelasyon':>17}")
    print("-" * 54)
    kor = {}
    for ad in X.columns:
        if ad == birincil:
            continue
        kx = X[ad].corr(X[birincil], method="spearman")
        kn = N[ad].corr(N[birincil], method="spearman")
        kor[ad] = {"x": float(kx), "nbs": float(kn)}
        print(f"{ad:<20}{kx:>15.4f}{kn:>17.4f}")
    print(
        "\n  Korelasyon 1'e cok yakinsa referans secimi siralamayi degil,\n"
        "  yalnizca mutlak degeri kaydiriyor demektir."
    )

    # ── 3. Yapi gecerliligi ─────────────────────────────────────────────
    baslik("3. Yapi gecerliligi -- X, NOVA gruplarinda monotonik mi?")
    print(f"{'varyant':<20}{'NOVA 1':>9}{'NOVA 3':>9}{'NOVA 4':>9}{'sonuc':>12}")
    print("-" * 60)
    mono = {}
    for ad in X.columns:
        gecici = df.assign(x=X[ad])
        o = gecici[gecici["nova_group"] != 2].groupby("nova_group")["x"].median()
        m = o.is_monotonic_decreasing
        mono[ad] = bool(m)
        print(
            f"{ad:<20}{o.get(1, float('nan')):>9.1f}{o.get(3, float('nan')):>9.1f}"
            f"{o.get(4, float('nan')):>9.1f}{'monotonik' if m else 'DEGIL':>12}"
        )
    print("\n  NOVA 2 haric tutuldu -- mutfak bilesenleri ayri olcekte.")

    # ── 4. En cok kayan urunler ─────────────────────────────────────────
    baslik("4. Fark nerede yogunlasiyor?")
    en_uzak = max(kor, key=lambda a: abs(kor[a]["x"] - 1.0)) if kor else None
    for ad in X.columns:
        if ad == birincil:
            continue
        fark = (X[ad] - X[birincil]).dropna()
        print(f"\n  {ad}  (birincile gore)")
        print(f"    ortalama fark : {fark.mean():+7.2f} puan")
        print(f"    en buyuk artis: {fark.max():+7.2f}")
        print(f"    en buyuk dusus: {fark.min():+7.2f}")
        alt = df.assign(f=X[ad] - X[birincil]).nsmallest(3, "f")
        for _, r in alt.iterrows():
            print(f"      {str(r['product_name'])[:44]:<46}{r['f']:+6.1f}")

    # ── Kaydet ──────────────────────────────────────────────────────────
    RAPOR.parent.mkdir(parents=True, exist_ok=True)
    with open(RAPOR, "w", encoding="utf-8") as f:
        json.dump(
            {
                "n": len(df),
                "birincil": birincil,
                "varyant_sayisi": len(varyantlar),
                "dagilim": {
                    ad: {
                        "ortanca": float(X[ad].median()),
                        "std": float(X[ad].std()),
                        "q25": float(X[ad].quantile(0.25)),
                        "q75": float(X[ad].quantile(0.75)),
                    }
                    for ad in X.columns
                },
                "korelasyon": kor,
                "monotonluk": mono,
                "not": (
                    "hesap_tabani henuz uygulanmadi; TARAMA'daki 12 tanimdan "
                    f"{len(varyantlar)} tanesi farkli sonuc uretiyor."
                ),
            },
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"\nKaydedildi: {RAPOR.name}")


if __name__ == "__main__":
    main()
