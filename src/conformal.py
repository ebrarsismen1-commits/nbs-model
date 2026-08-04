"""Conformal prediction -- kalibre edilmis belirsizlik.

FARK NE
    src/skorla.py icindeki bant SEZGISEL: "ikinci en olasi sinifa dusen
    kutle tam tersine kayarsa ne olur" mantigiyla hesaplaniyor. Makul ama
    hicbir sey garanti etmiyor.

    Conformal prediction bunun GARANTILI hali:

        "Bu urunun gercek NOVA sinifi, verdigim kumenin icindedir --
         en az %90 olasilikla."

    Garanti dagilimdan bagimsiz (distribution-free) ve sonlu ornekte
    gecerli. Tek varsayim: kalibrasyon ve test verisi degistirilebilir
    (exchangeable) olmali.

YONTEM -- LAC (Least Ambiguous set-valued Classifier)
    1. Kalibrasyon kumesinde her ornek icin uygunsuzluk skoru:
           s_i = 1 - p_model(gercek sinif)
       Model dogru sinifa dusuk olasilik verdiyse skor yuksek olur.

    2. Istenen kapsama 1-alpha icin esik:
           q = ceil((n+1)(1-alpha)) / n  yuzdeligi
       (+1 duzeltmesi sonlu ornek garantisi icin gerekli)

    3. Yeni urun icin tahmin kumesi:
           { sinif : p(sinif) >= 1 - q }

    Kume tek elemanliysa model emin; iki-uc elemanliysa belirsizlik var;
    bos kalabilir (o zaman en olasi sinif dondurulur).

NBS'YE BAGLANMASI
    Tahmin kumesi NOVA siniflarinin araligini verir. Y ekseni p1 ve p4'ten
    hesaplandigi icin, kume {3,4} ise Y'nin alabilecegi aralik bellidir.
    Boylece NBS bandi sezgisel degil KALIBRE olur.

KAYNAK
    Vovk, Gammerman & Shafer (2005), Algorithmic Learning in a Random World.
    Sadinle, Lei & Wasserman (2019), Least ambiguous set-valued classifiers.

Kullanim:
    .venv/Scripts/python.exe -m src.conformal
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
VERI = ROOT / "data" / "processed" / "egitim_skorlu.parquet"
CIKTI = Path(__file__).resolve().parent / "conformal.json"
RAPOR = ROOT / "reports" / "conformal.json"

SINIFLAR = (1, 2, 3, 4)
ALPHA = 0.10  # hedef kapsama %90


def olasilik_matrisi(df: pd.DataFrame) -> np.ndarray:
    return df[[f"p{g}" for g in SINIFLAR]].to_numpy()


def uygunsuzluk(P: np.ndarray, y: np.ndarray) -> np.ndarray:
    """s = 1 - p(gercek sinif). Yuksek skor = model yaniliyor."""
    idx = np.array([SINIFLAR.index(v) for v in y])
    return 1.0 - P[np.arange(len(y)), idx]


def esik_hesapla(skorlar: np.ndarray, alpha: float = ALPHA) -> float:
    """Sonlu ornek duzeltmeli yuzdelik.

    ceil((n+1)(1-alpha))/n -- bu duzeltme olmadan kapsama garantisi
    asimptotik kalir, sonlu ornekte hafif altta kalir.
    """
    n = len(skorlar)
    seviye = min(np.ceil((n + 1) * (1 - alpha)) / n, 1.0)
    return float(np.quantile(skorlar, seviye, method="higher"))


def tahmin_kumeleri(P: np.ndarray, esik: float) -> list[tuple[int, ...]]:
    """{ sinif : p(sinif) >= 1 - esik }. Bos kalirsa en olasi sinif."""
    dahil = P >= (1.0 - esik)
    kumeler = []
    for i in range(len(P)):
        k = tuple(s for j, s in enumerate(SINIFLAR) if dahil[i, j])
        kumeler.append(k if k else (SINIFLAR[int(P[i].argmax())],))
    return kumeler


# ─────────────────────────────────────────────────────────────────────────
# Tahmin kumesinden NBS bandina
#
# Y = 100 x (1 + p1 - p4) / 2 oldugu icin, bir sinifin KESIN oldugu
# varsayilirsa Y'nin alacagi deger bellidir:
#
#     NOVA 1 -> p1=1, p4=0 -> Y = 100
#     NOVA 2 -> p1=0, p4=0 -> Y =  50
#     NOVA 3 -> p1=0, p4=0 -> Y =  50
#     NOVA 4 -> p1=0, p4=1 -> Y =   0
#
# 2 ve 3'un ayni degeri almasi FPro'nun tasarimi: yalnizca uc siniflar
# siralanabilir sayiliyor, ara siniflar notr.
#
# Tahmin kumesi S ise, gercek sinif %90 olasilikla S icindedir; dolayisiyla
# gercek Y de min/max araligindadir. Bu, sezgisel bandin KALIBRE halidir.
# ─────────────────────────────────────────────────────────────────────────

SINIF_Y = {1: 100.0, 2: 50.0, 3: 50.0, 4: 0.0}


def kumeden_y_araligi(kume: tuple[int, ...]) -> tuple[float, float]:
    degerler = [SINIF_Y[s] for s in kume]
    return min(degerler), max(degerler)


def nbs_bandi(kumeler, x: np.ndarray, w: float) -> tuple[np.ndarray, np.ndarray]:
    """Kalibre NBS bandi. X'te belirsizlik yok; band yalnizca Y'den gelir."""
    alt = np.array([kumeden_y_araligi(k)[0] for k in kumeler])
    ust = np.array([kumeden_y_araligi(k)[1] for k in kumeler])
    return w * x + (1 - w) * alt, w * x + (1 - w) * ust


def esik_yukle() -> float:
    """Dondurulmus kalibrasyon esigi. Yoksa hata verir -- sessizce
    varsayilana dusmek, kalibrasyonu anlamsiz kilar."""
    if not CIKTI.exists():
        raise FileNotFoundError(
            f"{CIKTI.name} yok. Once: python -m src.conformal"
        )
    with open(CIKTI, encoding="utf-8") as f:
        return float(json.load(f)["esik"])


def bant_uret(df: pd.DataFrame, w: float, esik: float | None = None):
    """Bir veri cercevesi icin kalibre NBS bandi.

    (nbs_alt, nbs_ust, kume_boyutu) doner. X'i NaN olan satirlar NaN alir.
    """
    e = esik_yukle() if esik is None else esik
    P = olasilik_matrisi(df)
    kumeler = tahmin_kumeleri(P, e)
    x = df["X"].to_numpy()
    alt, ust = nbs_bandi(kumeler, x, w)
    boyut = np.array([len(k) for k in kumeler])
    return alt, ust, boyut


def degerlendir(kumeler, y, etiket: str) -> dict:
    kapsanan = np.array([g in k for k, g in zip(kumeler, y)])
    boyut = np.array([len(k) for k in kumeler])
    print(f"\n  {etiket}")
    print(f"    kapsama        : {kapsanan.mean() * 100:6.2f}%   (hedef {100 * (1 - ALPHA):.0f}%)")
    print(f"    ortalama boyut : {boyut.mean():6.3f} sinif")
    for b in (1, 2, 3, 4):
        pay = (boyut == b).mean()
        if pay > 0:
            print(f"      {b} sinifli : {pay * 100:5.2f}%")
    return {
        "kapsama": float(kapsanan.mean()),
        "ortalama_boyut": float(boyut.mean()),
        "boyut_dagilimi": {str(b): float((boyut == b).mean()) for b in (1, 2, 3, 4)},
    }


def sinif_bazli_kapsama(kumeler, y) -> dict:
    """Kosullu kapsama. LAC marjinal garanti verir; sinif bazinda
    sapma olabilir ve bu raporlanmali."""
    print("\n  sinif bazli kapsama (kosullu -- garanti KAPSAMINDA DEGIL)")
    sonuc = {}
    for g in SINIFLAR:
        m = y == g
        if m.sum() == 0:
            continue
        kap = np.array([g in k for k, dahil in zip(kumeler, m) if dahil]).mean()
        boy = np.array([len(k) for k, dahil in zip(kumeler, m) if dahil]).mean()
        sonuc[str(g)] = {"kapsama": float(kap), "boyut": float(boy)}
        print(f"    NOVA {g}: kapsama {kap * 100:6.2f}%   ortalama boyut {boy:.2f}   n={m.sum():,}")
    return sonuc


def main() -> None:
    df = pd.read_parquet(VERI)
    val = df[df["split"] == "val"]
    test = df[df["split"] == "test"]
    print(f"kalibrasyon (val) : {len(val):,}")
    print(f"degerlendirme     : {len(test):,}")
    print(f"hedef kapsama     : %{100 * (1 - ALPHA):.0f}")

    # ── Ana kurulum: val ile kalibre, test ile degerlendir ──────────────
    Pv, yv = olasilik_matrisi(val), val["nova_group"].to_numpy()
    Pt, yt = olasilik_matrisi(test), test["nova_group"].to_numpy()

    esik = esik_hesapla(uygunsuzluk(Pv, yv))
    print(f"\n{'=' * 66}\nKALIBRASYON\n{'=' * 66}")
    print(f"  uygunsuzluk esigi : {esik:.4f}")
    print(f"  dahil etme kurali : p(sinif) >= {1 - esik:.4f}")

    print(f"\n{'=' * 66}\nDEGERLENDIRME\n{'=' * 66}")
    kt = tahmin_kumeleri(Pt, esik)
    ana = degerlendir(kt, yt, "test bolmesi")
    kosullu = sinif_bazli_kapsama(kt, yt)

    # ── Kontrol: val erken durdurmada kullanildi, kalibrasyonu bozuyor mu?
    print(f"\n{'=' * 66}\nKONTROL -- val kirlenmesi\n{'=' * 66}")
    print("  val erken durdurmada kullanildi, olasiliklari hafif iyimser")
    print("  olabilir. Test'i ikiye bolup temiz kalibrasyon ile karsilastir:")
    yari = len(test) // 2
    t1, t2 = test.iloc[:yari], test.iloc[yari:]
    e2 = esik_hesapla(uygunsuzluk(olasilik_matrisi(t1), t1["nova_group"].to_numpy()))
    k2 = tahmin_kumeleri(olasilik_matrisi(t2), e2)
    temiz = degerlendir(k2, t2["nova_group"].to_numpy(), "test yarisi ile kalibre")
    fark = abs(ana["kapsama"] - temiz["kapsama"])
    print(f"\n  kapsama farki: {fark * 100:.2f} puan")
    print("  fark kucukse val kalibrasyonu guvenli kullanilabilir.")

    # ── Farkli kapsama seviyeleri ───────────────────────────────────────
    print(f"\n{'=' * 66}\nKAPSAMA-BOYUT DENGESI\n{'=' * 66}")
    print(f"{'hedef':>8}{'gerceklesen':>14}{'ort. boyut':>13}{'tek sinifli':>14}")
    print("-" * 50)
    seviyeler = {}
    for a in (0.20, 0.15, 0.10, 0.05, 0.01):
        e = esik_hesapla(uygunsuzluk(Pv, yv), a)
        k = tahmin_kumeleri(Pt, e)
        kap = np.mean([g in s for s, g in zip(k, yt)])
        boy = np.mean([len(s) for s in k])
        tek = np.mean([len(s) == 1 for s in k])
        seviyeler[f"{1 - a:.2f}"] = {
            "esik": float(e), "kapsama": float(kap),
            "ortalama_boyut": float(boy), "tek_sinifli": float(tek),
        }
        print(f"{100 * (1 - a):>7.0f}%{kap * 100:>13.2f}%{boy:>13.3f}{tek * 100:>13.2f}%")

    # ── NBS bandina etkisi ──────────────────────────────────────────────
    print(f"\n{'=' * 66}\nNBS BANDINA ETKISI\n{'=' * 66}")
    gecerli = test["X"].notna()
    alt, ust = nbs_bandi(
        [k for k, g in zip(kt, gecerli) if g],
        test.loc[gecerli, "X"].to_numpy(),
        0.5,
    )
    bant = ust - alt
    eski = test.loc[gecerli, "bant"].to_numpy()
    print(f"{'':22}{'kalibre':>12}{'sezgisel':>12}")
    print("-" * 46)
    print(f"{'ortalama bant':<22}{bant.mean():>11.1f}{np.nanmean(eski):>12.1f}")
    print(f"{'ortanca bant':<22}{np.median(bant):>11.1f}{np.nanmedian(eski):>12.1f}")
    print(f"{'bandi sifir olan':<22}{(bant == 0).mean() * 100:>10.1f}%{np.nanmean(eski == 0) * 100:>11.1f}%")
    print(
        "\n  Kalibre bant, tahmin kumesi tek sinifliysa SIFIR genisliktedir --\n"
        "  model o urunde %90 guvenle emin demektir. Sezgisel bant boyle bir\n"
        "  garanti vermiyordu."
    )

    # ── Kaydet ──────────────────────────────────────────────────────────
    payload = {
        "yontem": "LAC (Sadinle, Lei & Wasserman 2019)",
        "alpha": ALPHA,
        "esik": esik,
        "kalibrasyon_n": len(val),
        "degerlendirme_n": len(test),
        "test": ana,
        "sinif_bazli": kosullu,
        "temiz_kalibrasyon_kontrolu": temiz,
        "seviyeler": seviyeler,
        "not": (
            "Kapsama garantisi MARJINALDIR: tum urunler uzerinden ortalama "
            "olarak saglanir. Sinif bazinda (kosullu) sapma olabilir ve "
            "yukarida raporlanmistir."
        ),
    }
    for yol in (CIKTI, RAPOR):
        yol.parent.mkdir(parents=True, exist_ok=True)
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"\nKaydedildi: {CIKTI.name} ve reports/{RAPOR.name}")


if __name__ == "__main__":
    main()
