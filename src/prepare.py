"""Open Food Facts dump'ini calisilabilir bir Parquet'e indirger.

OFF'un 'csv' dosyasi aslinda TAB ile ayrilmis, 211 kolonlu ve ~4,5M satir.
Tamamini RAM'e almak yerine DuckDB ile disk uzerinden streaming okuyup
yalnizca projenin ihtiyaci olan kolonlari tipli biçimde yaziyoruz.

Neden all_varchar + TRY_CAST:
    DuckDB'nin otomatik tip cikarimi bu dosyada sessizce satir dusuruyor
    (bir kolonda tek bir bozuk deger tum kolonu patlatiyor). Once hepsini
    metin okuyup TRY_CAST ile ceviriyoruz: bozuk deger NULL olur, satir
    kaybolmaz. Kac degerin bu yuzden NULL oldugu profile.py'da olculur.

Kullanim:
    .venv/Scripts/python.exe src/prepare.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "products.csv.gz"
OUT = ROOT / "data" / "interim" / "products.parquet"

# Kimlik ve baglam
ID_COLS = [
    "code",
    "product_name",
    "brands",
    "categories_en",
    "countries_en",
    "last_modified_datetime",
]

# Hedef degiskenler ve mevcut skorlar (karsilastirma icin)
LABEL_COLS = [
    "nova_group",
    "nutriscore_score",
    "nutriscore_grade",
    "environmental_score_grade",
    "additives_n",
]

# BDS'nin X bileseni -- bildirideki 7 makro + enerji ve sodyum
MACRO_COLS = [
    "energy-kcal_100g",
    "proteins_100g",
    "fat_100g",
    "saturated-fat_100g",
    "carbohydrates_100g",
    "sugars_100g",
    "fiber_100g",
    "salt_100g",
    "sodium_100g",
    "fruits-vegetables-legumes_100g",
]

# Mikro besinler -- doluluklari dusuk, iddianin test edilmesi icin
MICRO_COLS = [
    "vitamin-a_100g",
    "vitamin-c_100g",
    "vitamin-e_100g",
    "vitamin-d_100g",
    "vitamin-b12_100g",
    "calcium_100g",
    "iron_100g",
    "potassium_100g",
    "magnesium_100g",
    "zinc_100g",
]

NUMERIC_COLS = LABEL_COLS[1:] + MACRO_COLS + MICRO_COLS  # nova_group haric


def build_select() -> str:
    parts = [f'"{c}"' for c in ID_COLS]
    # nova_group 1-4 arasi kucuk tamsayi; bozuk degerler NULL'a dusmeli
    parts.append('TRY_CAST("nova_group" AS TINYINT) AS nova_group')
    parts += [f'TRY_CAST("{c}" AS DOUBLE) AS "{c}"' for c in NUMERIC_COLS]
    return ",\n    ".join(parts)


def main() -> int:
    if not RAW.exists():
        print(f"HATA: {RAW} yok. Once dump indirilmeli.", file=sys.stderr)
        return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()

    read = (
        f"read_csv('{RAW.as_posix()}', "
        "delim='\\t', header=true, quote='', escape='', "
        "all_varchar=true, ignore_errors=true, "
        "null_padding=true, sample_size=-1)"
    )

    print(f"okunuyor : {RAW.name}")
    t0 = time.time()
    con.execute(
        f"COPY (SELECT {build_select()} FROM {read}) "
        f"TO '{OUT.as_posix()}' (FORMAT parquet, COMPRESSION zstd)"
    )

    n_row = con.execute(f"SELECT count(*) FROM '{OUT.as_posix()}'").fetchone()[0]
    n_col = len(ID_COLS) + 1 + len(NUMERIC_COLS)
    mb = OUT.stat().st_size / 1024**2
    print(
        f"bitti    : {n_row:,} satir - {n_col} kolon - "
        f"{mb:,.0f} MB - {time.time() - t0:.0f} sn"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
