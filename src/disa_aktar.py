"""Skorlanmis katalogu servis icin SQLite'a aktarir.

ILND uygulamasinin taramalarinin cogu bu tabloyla karsilanir: barkod gelir,
skor doner. Model yuklenmez, formul kosulmaz, ~1 ms.

Model yalnizca dokumde OLMAYAN urunler icin gerekir -- kullanici besin
degerlerini girdiginde veya etiketi fotografladiginda. Bu ayrim onemli:
servisin %90'i modelsiz calisir, model soguk yuklemesi 26 saniye surdugu
icin bu ciddi bir kazanc.

Cikti tek dosya. Kopyalanabilir, konteynere gomulebilir, surumlenebilir.

Kullanim:
    .venv/Scripts/python.exe -m src.disa_aktar
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
ISLENMIS = ROOT / "data" / "processed"
CIKTI = ISLENMIS / "nbs_katalog.sqlite"

KAYNAKLAR = ("egitim_skorlu", "etiketsiz_skorlu")
KOLONLAR = ["code", "product_name", "brands", "NBS", "NBS_alt", "NBS_ust",
            "durum", "guven"]

SEMA = """
CREATE TABLE urun (
    barkod    TEXT PRIMARY KEY,
    ad        TEXT,
    marka     TEXT,
    nbs       REAL,
    nbs_alt   REAL,
    nbs_ust   REAL,
    durum     TEXT NOT NULL,
    guven     REAL
);
CREATE INDEX idx_durum ON urun(durum);
"""


def normalize_barkod(s: pd.Series) -> pd.Series:
    """GTIN normalizasyonu -- src/usda.py'dekiyle ayni kural.

    UPC-A (12 hane) ile EAN-13 (13 hane) ayni urunu gosterebiliyor; aradaki
    fark bastaki sifir. Uygulama hangi bicimde okursa okusun ayni satiri
    bulmali, o yuzden rakam disi karakterler atilip bastaki sifirlar
    kirpiliyor.
    """
    return s.astype(str).str.replace(r"[^0-9]", "", regex=True).str.lstrip("0")


def yukle() -> pd.DataFrame:
    parcalar = [pd.read_parquet(ISLENMIS / f"{ad}.parquet", columns=KOLONLAR)
                for ad in KAYNAKLAR]
    d = pd.concat(parcalar, ignore_index=True)
    d.columns = ["barkod", "ad", "marka", "nbs", "nbs_alt", "nbs_ust",
                 "durum", "guven"]
    d["barkod"] = normalize_barkod(d["barkod"])
    d = d[d["barkod"].str.len() > 0]
    # Ayni barkod birden fazla satirda olursa skoru olani tut.
    d = d.sort_values("nbs", na_position="last").drop_duplicates("barkod", keep="first")
    return d


def main() -> None:
    print("[1] Skorlanmis katalog okunuyor...")
    d = yukle()
    print(f"    {len(d):,} benzersiz barkod")

    if CIKTI.exists():
        CIKTI.unlink()
    print(f"\n[2] {CIKTI.name} yaziliyor...")
    con = sqlite3.connect(CIKTI)
    con.executescript(SEMA)
    d.to_sql("urun", con, if_exists="append", index=False, chunksize=50_000)
    con.execute("ANALYZE")
    con.commit()

    print("\n[3] Dogrulama")
    n = con.execute("SELECT count(*) FROM urun").fetchone()[0]
    print(f"    satir: {n:,}")
    for durum, adet in con.execute(
        "SELECT durum, count(*) FROM urun GROUP BY durum ORDER BY 2 DESC"
    ):
        print(f"      {durum:<18}{adet:>9,}   %{adet / n * 100:5.1f}")

    ornek = con.execute(
        "SELECT barkod, ad, nbs, durum FROM urun WHERE durum='aralikli' LIMIT 1"
    ).fetchone()
    print(f"\n    ornek satir: {ornek}")
    con.close()

    mb = CIKTI.stat().st_size / 1024**2
    print(f"\nKaydedildi: {CIKTI.name}  ({mb:,.0f} MB)")
    print("Servise tek dosya olarak kopyalanir; model gerektirmez.")


if __name__ == "__main__":
    main()
