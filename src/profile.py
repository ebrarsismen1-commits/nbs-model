"""Veri setinin ilk profili -- bildirideki iddialari veriyle karsilastirir.

Uc soru:
  1. "1,26 milyon" hangi filtrenin sonucu?
  2. Cogunluk sinifini tahmin eden aptal bir model kac tutturur?
     (bildiri %67,3 genel dogruluk bildiriyor -- baz cizginin ustunde mi?)
  3. Mikro besin iddiasi kac urunle desteklenebilir?

Kullanim:
    .venv/Scripts/python.exe src/profile.py
"""

from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
PQ = (ROOT / "data" / "interim" / "products.parquet").as_posix()

MACRO7 = [
    "proteins_100g",
    "fat_100g",
    "carbohydrates_100g",
    "sugars_100g",
    "fiber_100g",
    "salt_100g",
    "saturated-fat_100g",
]
MICRO4 = ["vitamin-a_100g", "vitamin-c_100g", "calcium_100g", "iron_100g"]

HAS_MACRO = " AND ".join(f'"{c}" IS NOT NULL' for c in MACRO7)
HAS_MICRO = " AND ".join(f'"{c}" IS NOT NULL' for c in MICRO4)
HAS_NOVA = "nova_group IS NOT NULL AND nova_group BETWEEN 1 AND 4"

# Biyolojik olarak imkansiz kayitlar (bildiri: "200 g protein/100 g" ornegi)
PLAUSIBLE = """
    proteins_100g BETWEEN 0 AND 100 AND fat_100g BETWEEN 0 AND 100
AND carbohydrates_100g BETWEEN 0 AND 100 AND sugars_100g BETWEEN 0 AND 100
AND fiber_100g BETWEEN 0 AND 100 AND salt_100g BETWEEN 0 AND 100
AND "saturated-fat_100g" BETWEEN 0 AND 100
AND (proteins_100g + fat_100g + carbohydrates_100g) <= 100
"""


def rule(title: str) -> None:
    print(f"\n{'=' * 62}\n{title}\n{'=' * 62}")


def main() -> None:
    con = duckdb.connect()
    con.execute(f"CREATE VIEW p AS SELECT * FROM '{PQ}'")
    total = con.execute("SELECT count(*) FROM p").fetchone()[0]

    # --- 1. Filtre merdiveni -------------------------------------------
    rule('1. "1,26 milyon" hangi filtrenin sonucu?')
    steps = [
        ("dump'taki tum urunler", "1=1"),
        ("NOVA etiketi olanlar", HAS_NOVA),
        ("7 makronun hepsi dolu", HAS_MACRO),
        ("makro + NOVA", f"({HAS_MACRO}) AND {HAS_NOVA}"),
        ("makro + NOVA + biyolojik gecerli", f"({HAS_MACRO}) AND {HAS_NOVA} AND ({PLAUSIBLE})"),
        ("+ 4 mikro besin", f"({HAS_MACRO}) AND {HAS_NOVA} AND ({PLAUSIBLE}) AND ({HAS_MICRO})"),
    ]
    print(f"{'filtre':<38}{'kalan':>12}{'oran':>9}")
    print("-" * 60)
    for label, where in steps:
        k = con.execute(f"SELECT count(*) FROM p WHERE {where}").fetchone()[0]
        print(f"{label:<38}{k:>12,}{k / total * 100:>8.2f}%")

    # --- 2. Baz cizgi ---------------------------------------------------
    rule("2. Baz cizgi -- 'hepsine cogunluk sinifi de' kac tutturur?")
    model_set = f"({HAS_MACRO}) AND {HAS_NOVA} AND ({PLAUSIBLE})"
    rows = con.execute(f"""
        SELECT nova_group, count(*) AS n
        FROM p WHERE {model_set}
        GROUP BY 1 ORDER BY 1
    """).fetchall()
    n_model = sum(r[1] for r in rows)
    print(f"modellenebilir kume: {n_model:,} urun\n")
    for g, k in rows:
        bar = "#" * int(k / n_model * 44)
        print(f"  NOVA {g}  {k:>9,}  {k / n_model * 100:5.2f}%  {bar}")
    base = max(r[1] for r in rows) / n_model * 100
    print(f"\n  BAZ CIZGI (cogunluk sinifi)      : {base:.2f}%")
    print(f"  bildiride raporlanan genel dogruluk: 67.30%")
    verdict = "ALTINDA -- model baz cizgiyi yenemiyor" if base > 67.30 else "USTUNDE -- model baz cizgiyi yeniyor"
    print(f"  sonuc                             : {verdict}")

    # --- 3. Mikro besin -------------------------------------------------
    rule("3. Mikro besin iddiasi ne kadar desteklenebilir?")
    micro_all = [
        "vitamin-a_100g", "vitamin-c_100g", "vitamin-d_100g", "vitamin-b12_100g",
        "calcium_100g", "iron_100g", "potassium_100g", "magnesium_100g", "zinc_100g",
    ]
    print(f"{'mikro besin':<22}{'modellenebilir kumede dolu':>28}")
    print("-" * 52)
    for c in micro_all:
        k = con.execute(
            f'SELECT count(*) FROM p WHERE {model_set} AND "{c}" IS NOT NULL'
        ).fetchone()[0]
        print(f"{c:<22}{k:>16,}{k / n_model * 100:>10.2f}%")


if __name__ == "__main__":
    main()
