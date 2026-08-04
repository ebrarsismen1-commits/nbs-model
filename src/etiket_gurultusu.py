"""Gurultulu etiketle ogrenme -- confident learning.

SORUN
    OFF'un NOVA etiketleri topluluk katkisi ve hatali olabiliyor. Bugun
    tanimsal celiski denetimiyle bunu gosterdik:

        Pure Cane Sugar      etiket NOVA 3   (saf seker NOVA 2 olmali)
        Pure Vegetable Oil   etiket NOVA 3   (sade yag NOVA 2 olmali)
        All Natural Sea Salt etiket NOVA 3

    Ama o denetim yalnizca ACIK celiskileri yakaliyordu (%0,90). Etiket
    hatalarinin cogu tanimsal celiski uretmiyor.

YONTEM -- Confident Learning (Northcutt, Jiang & Chuang, 2021)
    Fikir: model bir urune "%95 NOVA 2" diyorsa ve etiket "NOVA 3" ise,
    etiket muhtemelen yanlistir. Ama bu tek basina yeterli degil --
    modelin her sinifta ne kadar ozguven gosterdigi farkli.

    Bu yuzden sinif basina esik hesaplaniyor:

        t_j = o sinif etiketli urunlerde modelin o sinifa verdigi
              ortalama olasilik

    Bir urun (etiket i) su durumda supheli sayiliyor:
        j != i olan bir sinif icin p_j >= t_j  VE  j esigi gecenlerin en
        yuksegi

    Boylece "model kendi standartlarina gore emin" tanimi sinif bazinda
    kalibre olur.

KRITIK -- ORNEKLEM DISI OLASILIK ZORUNLU
    Modelin egitim verisindeki olasiliklari iyimserdir (ezberlemis
    olabilir). Confident learning ORNEKLEM DISI olasilik ister.
    Bu yuzden marka bazli GroupKFold ile capraz dogrulama yapiliyor:
    her urunun olasiligi, onu hic gormemis bir modelden geliyor.

    Marka bazli olmasi sart -- rastgele katlama ayni markanin benzer
    urunlerini boler ve olasiliklari yine iyimser cikar.

Kullanim:
    .venv/Scripts/python.exe -m src.etiket_gurultusu
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GroupKFold

from .dataset import grup_anahtari
from .features import model_matrisi
from .model import BAZ_CIZGI, TOHUM, sinif_raporu

ROOT = Path(__file__).resolve().parent.parent
ISLENMIS = ROOT / "data" / "processed"
VERI = ISLENMIS / "egitim.parquet"
OLASILIK = ISLENMIS / "capraz_olasiliklar.parquet"
RAPOR = ROOT / "reports" / "etiket_gurultusu.json"

SINIFLAR = (1, 2, 3, 4)
KAT = 5


def model_kur() -> LGBMClassifier:
    return LGBMClassifier(
        objective="multiclass",
        num_class=4,
        n_estimators=600,
        learning_rate=0.05,
        num_leaves=63,
        class_weight="balanced",
        random_state=TOHUM,
        n_jobs=-1,
        verbose=-1,
    )


def capraz_olasilik(df: pd.DataFrame) -> np.ndarray:
    """Marka bazli GroupKFold ile ornekleme disi olasiliklar.

    Her urunun olasiligi, o urunu (ve ayni markadan hicbir urunu)
    gormemis bir modelden gelir.
    """
    X = model_matrisi(df)
    y = df["nova_group"].to_numpy()
    gruplar = grup_anahtari(df)
    P = np.zeros((len(df), len(SINIFLAR)))

    kf = GroupKFold(n_splits=KAT)
    for k, (tr, te) in enumerate(kf.split(X, y, groups=gruplar), start=1):
        t0 = time.time()
        m = model_kur().fit(X.iloc[tr], y[tr])
        P[te] = m.predict_proba(X.iloc[te])
        print(f"    kat {k}/{KAT}  egitim={len(tr):>7,}  test={len(te):>7,}  {time.time() - t0:>5.0f} sn")
    return P


def sinif_esikleri(P: np.ndarray, y: np.ndarray) -> dict[int, float]:
    """t_j = j etiketli urunlerde modelin j'ye verdigi ortalama olasilik.

    Sinif basina kalibre esik -- modelin bazi siniflarda daha ozguvenli
    olmasi bu sekilde hesaba katiliyor.
    """
    return {
        g: float(P[y == g, i].mean()) if (y == g).any() else 1.0
        for i, g in enumerate(SINIFLAR)
    }


def supheli_bul(P: np.ndarray, y: np.ndarray, esik: dict[int, float]):
    """(supheli_maske, onerilen_etiket) doner."""
    t = np.array([esik[g] for g in SINIFLAR])
    gecen = P >= t                      # her sinif kendi esigini gecti mi
    puan = np.where(gecen, P, -np.inf)  # gecmeyenler yarisma disi
    oneri_idx = puan.argmax(axis=1)
    oneri = np.array([SINIFLAR[i] for i in oneri_idx])
    hicbiri = ~gecen.any(axis=1)
    oneri[hicbiri] = y[hicbiri]         # hicbir sinif esigi gecmediyse dokunma
    return (oneri != y), oneri


def main() -> None:
    df = pd.read_parquet(VERI)
    y = df["nova_group"].to_numpy()
    print(f"veri: {len(df):,} urun")

    # ── Capraz dogrulama ────────────────────────────────────────────────
    if OLASILIK.exists():
        print(f"\n[1] {OLASILIK.name} bulundu, yeniden hesaplanmiyor")
        P = pd.read_parquet(OLASILIK)[[f"p{g}" for g in SINIFLAR]].to_numpy()
    else:
        print(f"\n[1] Marka bazli {KAT}-katli capraz dogrulama...")
        P = capraz_olasilik(df)
        pd.DataFrame(P, columns=[f"p{g}" for g in SINIFLAR]).to_parquet(
            OLASILIK, index=False
        )

    oos_dog = accuracy_score(y, [SINIFLAR[i] for i in P.argmax(axis=1)])
    print(f"    ornekleme disi dogruluk: {oos_dog:.4f}")

    # ── Supheli etiketler ───────────────────────────────────────────────
    print("\n[2] Sinif esikleri (modelin kendi ozguven standardi)")
    esik = sinif_esikleri(P, y)
    for g, t in esik.items():
        print(f"    NOVA {g}: {t:.4f}   n={(y == g).sum():>8,}")

    supheli, oneri = supheli_bul(P, y, esik)
    print(f"\n[3] Supheli etiket: {supheli.sum():,}  (%{supheli.mean() * 100:.2f})")

    print("\n    etiket -> onerilen")
    gecis = pd.crosstab(y[supheli], oneri[supheli])
    print("    " + gecis.to_string().replace("\n", "\n    "))

    # ── Ornekler ────────────────────────────────────────────────────────
    print("\n[4] En yuksek guvenli supheliler")
    guc = P.max(axis=1)
    idx = np.argsort(-guc * supheli)[:12]
    for i in idx:
        if not supheli[i]:
            continue
        ad = str(df["product_name"].iloc[i])[:44]
        print(f"    {ad:<46} etiket={y[i]} -> {oneri[i]}  p={guc[i]:.3f}")

    # ── Temizlenmis veriyle yeniden egitim ──────────────────────────────
    print("\n[5] Supheliler cikarilip yeniden egitim")
    tr = df["split"] == "train"
    te = df["split"] == "test"
    X = model_matrisi(df)

    temiz_tr = tr & ~supheli
    print(f"    egitim: {tr.sum():,} -> {temiz_tr.sum():,}  ({supheli[tr].sum():,} cikarildi)")
    print("    NOT: test bolmesine DOKUNULMADI -- supheli etiketler orada")
    print("          duruyor. Aksi halde kendi kendimizi dogrulamis olurduk.")

    sonuc = {}
    for ad, maske in (("once", tr), ("sonra", temiz_tr)):
        m = model_kur().fit(X[maske], y[maske])
        tahmin = m.predict(X[te])
        sonuc[ad] = {
            "dogruluk": float(accuracy_score(y[te], tahmin)),
            "makro_f1": float(f1_score(y[te], tahmin, average="macro")),
        }
        print(f"\n    {ad:<6} dogruluk={sonuc[ad]['dogruluk']:.4f}  "
              f"makro F1={sonuc[ad]['makro_f1']:.4f}")

    fark = sonuc["sonra"]["dogruluk"] - sonuc["once"]["dogruluk"]
    print(f"\n    fark: {fark * 100:+.2f} puan")
    print("    Pozitifse temizlik ise yaradi. Negatifse cikarilan urunler")
    print("    hatali etiket degil, ZOR ornekti -- model onlardan ogreniyordu.")

    # ── Tanimsal denetimle capraz kontrol ───────────────────────────────
    print("\n[6] Tanimsal celiski denetimiyle ortusme")
    try:
        from .etiket_denetimi import kurallari_uygula

        K = kurallari_uygula(df)
        celiskili = K.any(axis=1).to_numpy()
        ortak = (supheli & celiskili).sum()
        print(f"    confident learning supheli : {supheli.sum():,}")
        print(f"    tanimsal celiski           : {celiskili.sum():,}")
        print(f"    ikisinde de                : {ortak:,}")
        if celiskili.sum():
            print(f"    tanimsal celiskilerin %{ortak / celiskili.sum() * 100:.1f}'i "
                  "confident learning tarafindan da yakalandi")
    except Exception as e:  # pragma: no cover
        print(f"    atlandi: {e}")

    # ── Kaydet ──────────────────────────────────────────────────────────
    df.assign(supheli=supheli, onerilen_etiket=oneri).to_parquet(
        ISLENMIS / "etiket_denetimli.parquet", index=False
    )
    RAPOR.parent.mkdir(parents=True, exist_ok=True)
    with open(RAPOR, "w", encoding="utf-8") as f:
        json.dump(
            {
                "yontem": "Confident Learning (Northcutt ve ark. 2021)",
                "kat": KAT,
                "n": len(df),
                "ornekleme_disi_dogruluk": float(oos_dog),
                "sinif_esikleri": {str(k): v for k, v in esik.items()},
                "supheli_sayisi": int(supheli.sum()),
                "supheli_orani": float(supheli.mean()),
                "yeniden_egitim": sonuc,
                "fark_puan": float(fark * 100),
                "baz_cizgi": BAZ_CIZGI,
            },
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"\nKaydedildi: {RAPOR.name} · etiket_denetimli.parquet")


if __name__ == "__main__":
    main()
