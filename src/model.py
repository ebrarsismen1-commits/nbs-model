"""NOVA siniflandiricisi -- projedeki TEK ogrenme gorevi.

Model NOVA'yi tahmin eder. NBS tahmin EDILMEZ; model'in urettigi
olasiliklardan (p1, p4) Y ekseni hesaplanir, X formulden gelir.
Bu ayrim sayesinde onceki kurulumdaki dairesellik yapisal olarak yok.

BAZ CIZGI ZORUNLU
    Cogunluk sinifini tahmin eden aptal bir model bu veride %59,12
    tutturuyor. Bir siniflandiricinin "iyi" olmasi bu sayiyi gecmesine
    bagli. Baz cizgi raporlanmadan verilen dogruluk yorumlanamaz --
    onceki bildiride bu eksikti.

SINIF DENGESIZLIGI
    NOVA 4 %59,4 · NOVA 2 %3,1 -- 19 kat fark. `class_weight="balanced"`
    ile ele aliniyor. FoodProX (Menichetti ve ark. 2023) SMOTE kullanmis;
    alternatif olarak denenebilir.

Kullanim:
    .venv/Scripts/python.exe -m src.model
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, early_stopping, log_evaluation
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.preprocessing import StandardScaler

from .features import model_matrisi

ROOT = Path(__file__).resolve().parent.parent
VERI = ROOT / "data" / "processed" / "egitim.parquet"
AGIRLIK = ROOT / "data" / "processed" / "nova_lgbm.joblib"
METRIK = ROOT / "reports" / "nova_metrikler.json"

HEDEF = "nova_group"
TOHUM = 42

# MANIFEST.md'de olculmus. Model bunu gecmezse bir sey yanlis.
BAZ_CIZGI = 0.5912
# Gurultulu topluluk etiketlerinde bu degerin ustu gercekci degil.
SIZINTI_ESIGI = 0.95


def bol(df: pd.DataFrame, ad: str) -> tuple[pd.DataFrame, np.ndarray]:
    alt = df[df["split"] == ad]
    return model_matrisi(alt), alt[HEDEF].to_numpy()


def sinif_raporu(y, tahmin, etiket: str) -> dict:
    dog = accuracy_score(y, tahmin)
    makro_f1 = f1_score(y, tahmin, average="macro")
    km = confusion_matrix(y, tahmin, labels=[1, 2, 3, 4])
    recall = km.diagonal() / km.sum(axis=1)
    print(f"\n  {etiket}")
    print(f"    dogruluk   : {dog:.4f}   (baz cizgi {BAZ_CIZGI:.4f})")
    print(f"    makro F1   : {makro_f1:.4f}")
    for i, g in enumerate([1, 2, 3, 4]):
        print(f"    NOVA {g} recall: {recall[i]:.4f}   n={km.sum(axis=1)[i]:,}")
    return {
        "dogruluk": float(dog),
        "makro_f1": float(makro_f1),
        "recall": {str(g): float(recall[i]) for i, g in enumerate([1, 2, 3, 4])},
        "karisiklik_matrisi": km.tolist(),
    }


def kapi(dogruluk: float) -> None:
    """Sizinti kapisi -- tests/test_leakage.py ile ayni esikler."""
    if dogruluk <= BAZ_CIZGI:
        raise AssertionError(
            f"Dogruluk {dogruluk:.4f} <= baz cizgi {BAZ_CIZGI:.4f}. "
            "Model cogunluk sinifini tahmin etmekten kotu."
        )
    if dogruluk >= SIZINTI_ESIGI:
        raise AssertionError(
            f"Dogruluk {dogruluk:.4f} >= {SIZINTI_ESIGI}. "
            "Gurultulu etiketlerde bu deger gercekci degil -- sizinti aranmali."
        )


def main() -> None:
    print(f"[1] {VERI.name} okunuyor...")
    df = pd.read_parquet(VERI)
    Xtr, ytr = bol(df, "train")
    Xva, yva = bol(df, "val")
    Xte, yte = bol(df, "test")
    print(f"    train {len(Xtr):,} · val {len(Xva):,} · test {len(Xte):,}")
    print(f"    ozellik: {Xtr.shape[1]}")

    metrikler: dict = {"ozellikler": list(Xtr.columns), "baz_cizgi": BAZ_CIZGI}

    # ── Baz cizgiler ────────────────────────────────────────────────────
    print("\n[2] Baz cizgiler")
    aptal = DummyClassifier(strategy="most_frequent").fit(Xtr, ytr)
    metrikler["cogunluk"] = sinif_raporu(yte, aptal.predict(Xte), "cogunluk sinifi")

    olcek = StandardScaler()
    lin = LogisticRegression(max_iter=300, n_jobs=-1, random_state=TOHUM)
    lin.fit(olcek.fit_transform(Xtr.fillna(0)), ytr)
    metrikler["dogrusal"] = sinif_raporu(
        yte, lin.predict(olcek.transform(Xte.fillna(0))), "lojistik regresyon"
    )

    # ── LightGBM ────────────────────────────────────────────────────────
    print("\n[3] LightGBM egitiliyor...")
    t0 = time.time()
    model = LGBMClassifier(
        objective="multiclass",
        num_class=4,
        n_estimators=1500,
        learning_rate=0.05,
        num_leaves=63,
        class_weight="balanced",  # NOVA 2 sadece %3,1
        random_state=TOHUM,
        n_jobs=-1,
        verbose=-1,
    )
    model.fit(
        Xtr,
        ytr,
        eval_set=[(Xva, yva)],
        eval_metric="multi_logloss",
        callbacks=[early_stopping(100, verbose=False), log_evaluation(0)],
    )
    print(f"    {time.time() - t0:.0f} sn · {model.best_iteration_} agac")

    metrikler["lightgbm"] = sinif_raporu(yte, model.predict(Xte), "LightGBM (test)")

    # ── Kapi ────────────────────────────────────────────────────────────
    print("\n[4] Sizinti kapisi")
    kapi(metrikler["lightgbm"]["dogruluk"])
    print("    gecti")

    # ── Ozellik onemi ───────────────────────────────────────────────────
    print("\n[5] En etkili 10 ozellik")
    onem = (
        pd.Series(model.booster_.feature_importance("gain"), index=Xtr.columns)
        .sort_values(ascending=False)
    )
    for ad, v in onem.head(10).items():
        print(f"    {ad:<32}{v:>14,.0f}")
    metrikler["ozellik_onemi"] = {k: float(v) for k, v in onem.items()}

    # ── Kaydet ──────────────────────────────────────────────────────────
    AGIRLIK.parent.mkdir(parents=True, exist_ok=True)
    METRIK.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "ozellikler": list(Xtr.columns)}, AGIRLIK)
    with open(METRIK, "w", encoding="utf-8") as f:
        json.dump(metrikler, f, indent=2, ensure_ascii=False)
    print(f"\n[6] Kaydedildi: {AGIRLIK.name} · {METRIK.name}")


def olasilik_uret(df: pd.DataFrame) -> pd.DataFrame:
    """Egitilmis modelden p1..p4 uretir. Y ekseni bunlardan hesaplanir."""
    paket = joblib.load(AGIRLIK)
    model, ozellikler = paket["model"], paket["ozellikler"]
    X = model_matrisi(df).reindex(columns=ozellikler)
    P = model.predict_proba(X)
    return pd.DataFrame(
        {f"p{g}": P[:, i] for i, g in enumerate(model.classes_)}, index=df.index
    )


if __name__ == "__main__":
    main()
