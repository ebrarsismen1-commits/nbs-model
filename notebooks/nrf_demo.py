"""NRF9.3'u gercek urunlerde hesaplayip gosterir -- ogretici amacli taslak.

DIKKAT: Bu son hali degil. Referans degerler su an ABD gunluk degerleri (DV).
TUBER'e gecis karari verilmedi. Ayrica NRF orijinali EKLENMIS seker kullanir,
OFF'ta yalnizca TOPLAM seker var -- bu sapma raporda beyan edilmeli.

Kullanim:
    .venv/Scripts/python.exe src/nrf_demo.py
"""

from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
PQ = (ROOT / "data" / "interim" / "products.parquet").as_posix()

# Referans degerler, GRAM cinsinden (OFF her seyi gramda tutuyor).
# Kaynak: ABD Daily Value. TUBER karari verilince burasi degisecek.
QUALIFY = {
    "proteins_100g": 50.0,
    "fiber_100g": 25.0,
    "vitamin-a_100g": 0.0009,
    "vitamin-c_100g": 0.090,
    "calcium_100g": 1.0,
    "iron_100g": 0.018,
    "magnesium_100g": 0.4,
    "potassium_100g": 4.7,
}
LIMIT = {
    "saturated-fat_100g": 20.0,
    "sugars_100g": 50.0,
    "sodium_100g": 2.3,
}

# Biyolojik gecerlilik -- negatif ve tasma degerleri eleyen kapi
PLAUSIBLE = """
    proteins_100g BETWEEN 0 AND 100 AND fat_100g BETWEEN 0 AND 100
AND carbohydrates_100g BETWEEN 0 AND 100 AND sugars_100g BETWEEN 0 AND 100
AND fiber_100g BETWEEN 0 AND 100 AND salt_100g BETWEEN 0 AND 100
AND "saturated-fat_100g" BETWEEN 0 AND 100
AND (proteins_100g + fat_100g + carbohydrates_100g) <= 100
"""


def nrf_sql() -> str:
    """Her besin %DV'ye cevrilir, tesvik edilenler %100'de kirpilir."""
    plus = " + ".join(
        f'least(coalesce("{c}",0)/{rd}, 1.0)' for c, rd in QUALIFY.items()
    )
    minus = " + ".join(
        f'least(coalesce("{c}",0)/{rd}, 1.0)' for c, rd in LIMIT.items()
    )
    return f"(({plus}) - ({minus})) * 100"


def main() -> None:
    con = duckdb.connect()
    con.execute(f"CREATE VIEW p AS SELECT * FROM '{PQ}'")

    probes = [
        ("kola", "%coca%cola%"),
        ("zeytinyagi", "%olive oil%"),
        ("mercimek", "%lentil%"),
        ("protein bar", "%protein bar%"),
        ("ispanak", "%spinach%"),
        ("beyaz ekmek", "%white bread%"),
    ]

    print(f"{'urun':<14}{'NRF':>8}{'NOVA':>6}{'N-Score':>9}  {'ad':<40}")
    print("-" * 82)
    for label, pattern in probes:
        row = con.execute(f"""
            SELECT {nrf_sql()} AS nrf, nova_group, nutriscore_score,
                   substr(product_name, 1, 38)
            FROM p
            WHERE lower(product_name) LIKE '{pattern}'
              AND {PLAUSIBLE} AND nova_group IS NOT NULL
              AND proteins_100g IS NOT NULL AND fiber_100g IS NOT NULL
              AND calcium_100g IS NOT NULL AND iron_100g IS NOT NULL
            LIMIT 1
        """).fetchone()
        if row is None:
            print(f"{label:<14}{'-':>8}{'-':>6}{'-':>9}  (eslesme yok)")
            continue
        nrf, nova, ns, name = row
        ns_txt = f"{ns:.0f}" if ns is not None else "-"
        print(f"{label:<14}{nrf:>8.1f}{nova:>6}{ns_txt:>9}  {name}")

    print()
    print("=== modellenebilir kumede NRF dagilimi (NOVA grubuna gore) ===")
    rows = con.execute(f"""
        SELECT nova_group, count(*) AS n,
               round(median({nrf_sql()}), 1) AS ortanca
        FROM p
        WHERE {PLAUSIBLE} AND nova_group IS NOT NULL
          AND proteins_100g IS NOT NULL AND fiber_100g IS NOT NULL
        GROUP BY 1 ORDER BY 1
    """).fetchall()
    for g, n, med in rows:
        print(f"  NOVA {g}   n={n:>8,}   NRF ortanca={med:>7.1f}")


if __name__ == "__main__":
    main()
