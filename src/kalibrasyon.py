"""X'in olcek sinirlarini hesaplayip donduruyor.

Sorun suydu: ham NRF'in teorik araligi makro profilde -3..+2 ama gercek
gidalar bunu kullanmiyor. Olctugumde:

    %1  -1,829    %50  -0,244    %99  +0,803

Yani teorik araligin yarisi bile kullanilmiyor ve merkez kaymis. Teorik
aralikla dogrusal esleme yapinca butun urunler 55-60 bandina sikisiyordu,
skor ayirt etmiyordu.

Cozum: sinirlari veriden olcup (p1, p99) SABITLEMEK. Her kosuda yeniden
hesaplasaydim ayni urun farkli dump'ta farkli skor alirdi.

Yeni dump gelince bu script tekrar kosuluyor ve degisimi raporluyor --
sessizce guncellenmiyor.

Kullanim:
    .venv/Scripts/python.exe -m src.kalibrasyon
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import TARAMA, NBSConfig

ROOT = Path(__file__).resolve().parent.parent
VERI = ROOT / "data" / "processed" / "egitim.parquet"
CIKTI = Path(__file__).resolve().parent / "kalibrasyon.json"

ALT_YUZDELIK = 1.0
UST_YUZDELIK = 99.0


def anahtar(cfg: NBSConfig, profil: str) -> str:
    temel = "pri" if cfg.cinsiyet == "abd_dv" else cfg.protein_temeli
    return f"{profil}|{cfg.cinsiyet}|{temel}"


def hesapla(df: pd.DataFrame) -> dict:
    from .nbs import x_ekseni_df

    sonuc: dict[str, dict] = {}
    for cfg in TARAMA:
        for profil in ("makro", "tam"):
            k = anahtar(cfg, profil)
            if k in sonuc:
                continue
            _, ham = x_ekseni_df(df, cfg, profil)
            h = ham.dropna()
            if h.empty:
                continue
            sonuc[k] = {
                "alt": round(float(h.quantile(ALT_YUZDELIK / 100)), 6),
                "ust": round(float(h.quantile(UST_YUZDELIK / 100)), 6),
                "ortanca": round(float(h.median()), 6),
                "n": int(len(h)),
            }
    return sonuc


def yukle() -> dict:
    if not CIKTI.exists():
        return {}
    with open(CIKTI, encoding="utf-8") as f:
        return json.load(f).get("sinirlar", {})


def main() -> None:
    df = pd.read_parquet(VERI)
    yeni = hesapla(df)
    eski = yukle()

    if eski:
        print("=== DEGISIM RAPORU ===")
        for k, v in yeni.items():
            if k in eski:
                da = v["alt"] - eski[k]["alt"]
                du = v["ust"] - eski[k]["ust"]
                if abs(da) > 1e-6 or abs(du) > 1e-6:
                    print(f"  {k}: alt {da:+.4f}  ust {du:+.4f}")
        print()

    payload = {
        "aciklama": (
            "X ekseninin olcek sinirlari. Ham NRF'in bu araligi 0-100'e "
            "eslenir, disi kirpilir. Elle duzenlenmez -- src/kalibrasyon.py "
            "yeniden kosulur."
        ),
        "yuzdelikler": [ALT_YUZDELIK, UST_YUZDELIK],
        "kaynak_dump": "OFF 2026-07-31 (bkz. MANIFEST.md)",
        "sinirlar": yeni,
    }
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"{'anahtar':<34}{'alt':>9}{'ust':>9}{'genislik':>10}{'n':>10}")
    print("-" * 72)
    for k, v in sorted(yeni.items()):
        print(
            f"{k:<34}{v['alt']:>9.3f}{v['ust']:>9.3f}"
            f"{v['ust'] - v['alt']:>10.3f}{v['n']:>10,}"
        )
    print(f"\nKaydedildi: {CIKTI.name}")


if __name__ == "__main__":
    main()
