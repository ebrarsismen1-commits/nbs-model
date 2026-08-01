"""Diyetisyen denetim formu -- yuksek guvenli model-etiket celiskileri.

NEDEN KORLEME
    Diyetisyene OFF etiketi de model tahmini de GOSTERILMIYOR. Gosterilseydi
    cipa etkisi (anchoring) devreye girer, degerlendirme bagimsiz olmaktan
    cikardi. Uzman yalnizca urun bilgisine bakip kendi NOVA'sini atiyor;
    karsilastirma sonradan yapiliyor.

    Cevap anahtari ayri dosyada tutuluyor ve gonderilen dosyaya girmiyor.

NEDEN BU 2.221 URUN
    Modelin >= %90 guvenle tahmin ettigi ve OFF etiketiyle celistigi kayitlar.
    Dusuk guvenli ayrismalarin cogu NOVA 3/4 sinirindaki gercek belirsizlik;
    orada "kim hakli" sorusunun cevabi yok. Yuksek guvenli celiskilerde ise
    taraflardan biri acikca yaniliyor -- olculebilir olan bunlar.

Kullanim:
    .venv/Scripts/python.exe -m src.denetim_formu
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
ISLENMIS = ROOT / "data" / "processed"
ARA = ROOT / "data" / "interim"
CIKTI = ROOT / "reports" / "nova_denetim_formu.xlsx"
ANAHTAR = ARA / "denetim_cevap_anahtari.parquet"

YAZI = "Arial"
BASLIK_RENK = "1D9E75"
DOLDUR_RENK = "FAEEDA"
ONCELIK_RENK = "E1F5EE"

ORNEK_BOYUT = 300  # oncelikli alt kume; tamamini beklemek gercekci degil

SUTUNLAR = [
    ("sira", "Sira", 6),
    ("oncelik", "Oncelik", 9),
    ("code", "Barkod", 16),
    ("product_name", "Urun adi", 38),
    ("brands", "Marka", 20),
    ("ingredients_text", "Icindekiler", 60),
    ("additives_n", "Katki sayisi", 11),
    ("categories_en", "Kategori", 28),
    ("energy-kcal_100g", "Enerji kcal", 11),
    ("proteins_100g", "Protein g", 10),
    ("fat_100g", "Yag g", 9),
    ("saturated-fat_100g", "Doymus yag g", 12),
    ("carbohydrates_100g", "Karbonhidrat g", 13),
    ("sugars_100g", "Seker g", 9),
    ("fiber_100g", "Lif g", 8),
    ("salt_100g", "Tuz g", 8),
]

DOLDURULACAK = [
    ("nova_uzman", "NOVA (siz)", 12),
    ("gerekce", "Gerekce", 34),
    ("eminlik", "Eminlik", 13),
]


def veri_hazirla() -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_parquet(ISLENMIS / "egitim_skorlu.parquet")
    P = df[["p1", "p2", "p3", "p4"]].values
    df = df.assign(tahmin=P.argmax(axis=1) + 1, guven=P.max(axis=1))
    s = df[(df["tahmin"] != df["nova_group"]) & (df["guven"] >= 0.9)].copy()

    icerik = pd.read_parquet(ARA / "celiski_icerik.parquet")
    s = s.merge(icerik, on="code", how="left", suffixes=("", "_ham"))
    if "categories_en_ham" in s.columns:
        s["categories_en"] = s["categories_en_ham"].fillna(s["categories_en"])

    # Oncelikli ornek: etiket-tahmin cifti bazinda tabakali.
    # Icerik listesi olmayan urun onceliklendirilmez -- NOVA elle atanirken
    # tam olarak o listeye bakiliyor; onsuz uzman karar veremez.
    s["cift"] = s["nova_group"].astype(int).astype(str) + "->" + s["tahmin"].astype(str)
    uygun = s[s["ingredients_text"].notna() & (s["ingredients_text"].str.len() > 3)]
    ornek = (
        uygun.groupby("cift", group_keys=False)
        .apply(
            lambda g: g.sample(
                min(len(g), max(1, round(ORNEK_BOYUT * len(g) / len(uygun)))),
                random_state=42,
            )
        )
        .index
    )
    s["oncelik"] = ""
    s.loc[ornek, "oncelik"] = "ONCELIK"
    s = s.sort_values(["oncelik", "cift"], ascending=[False, True]).reset_index(drop=True)
    s["sira"] = range(1, len(s) + 1)

    anahtar = s[["code", "sira", "nova_group", "tahmin", "guven", "oncelik"]].copy()
    return s, anahtar


def yaz(s: pd.DataFrame) -> None:
    wb = Workbook()

    # ── Aciklama ────────────────────────────────────────────────────────
    a = wb.active
    a.title = "Aciklama"
    satirlar = [
        ("NOVA ETIKET DENETIMI", True, 14),
        ("", False, 11),
        ("Ne istiyoruz", True, 12),
        ("Her urun icin, yalnizca urun bilgisine bakarak NOVA sinifini", False, 11),
        ("atamanizi rica ediyoruz. 'NOVA (siz)' sutununa 1-4 arasi bir sayi", False, 11),
        ("secin, kisa bir gerekce yazin ve ne kadar emin oldugunuzu isaretleyin.", False, 11),
        ("", False, 11),
        ("Neden mevcut etiketi gostermiyoruz", True, 12),
        ("Bu urunlerde otomatik siniflandirma ile veri tabanindaki etiket", False, 11),
        ("celisiyor. Hangisinin hakli oldugunu olcmek istiyoruz. Size mevcut", False, 11),
        ("etiketi gosterseydik degerlendirmeniz ondan etkilenirdi; bu yuzden", False, 11),
        ("bilerek gizli tutuldu. Emin olamadiginiz urunde 'Emin degilim'", False, 11),
        ("isaretlemeniz de degerli bir bilgidir -- bos birakmayin.", False, 11),
        ("", False, 11),
        ("NOVA siniflari (Monteiro ve ark., 2019)", True, 12),
        ("1  Islenmemis / minimal islenmis: taze, dondurulmus, kurutulmus,", False, 11),
        ("   pastorize. Hicbir madde EKLENMEZ.", False, 11),
        ("2  Islenmis mutfak bileseni: yag, tereyagi, seker, tuz, bal, sirke,", False, 11),
        ("   nisasta. Tek basina yenmez, yemege girer.", False, 11),
        ("3  Islenmis gida: NOVA 1 + NOVA 2 birlesimi. Peynir, ekmek,", False, 11),
        ("   konserve sebze, recel, salamura.", False, 11),
        ("4  Ultra islenmis: endustriyel formulasyon. Kozmetik katkilar", False, 11),
        ("   (renklendirici, aroma, emulgator, tatlandirici), protein izolati,", False, 11),
        ("   hidrojene yag gibi mutfakta bulunmayan bilesenler.", False, 11),
        ("", False, 11),
        ("Nereden baslamali", True, 12),
        (f"Toplam {len(s):,} urun var; tamamini beklemiyoruz.", False, 11),
        ("'Oncelik' sutununda ONCELIK yazan satirlar tabakali secilmis bir", False, 11),
        ("alt kume. Once onlari doldurmaniz yeterli; istatistiksel sonuc", False, 11),
        ("cikarmak icin o kadari yeterli.", False, 11),
        ("", False, 11),
        ("Ilerleme", True, 12),
    ]
    for i, (metin, kalin, boy) in enumerate(satirlar, start=1):
        h = a.cell(row=i, column=1, value=metin)
        h.font = Font(name=YAZI, bold=kalin, size=boy)
    a.column_dimensions["A"].width = 78

    r = len(satirlar) + 1
    a.cell(row=r, column=1, value="Doldurulan urun").font = Font(name=YAZI)
    a.cell(row=r, column=2, value=f"=COUNTA(Degerlendirme!Q2:Q{len(s) + 1})").font = Font(name=YAZI, bold=True)
    a.cell(row=r + 1, column=1, value="Oncelikli kumede kalan").font = Font(name=YAZI)
    a.cell(
        row=r + 1, column=2,
        value=f'=COUNTIF(Degerlendirme!B2:B{len(s) + 1},"ONCELIK")'
              f"-COUNTIFS(Degerlendirme!B2:B{len(s) + 1},\"ONCELIK\","
              f"Degerlendirme!Q2:Q{len(s) + 1},\"<>\")",
    ).font = Font(name=YAZI, bold=True)
    a.column_dimensions["B"].width = 14

    # ── Degerlendirme ───────────────────────────────────────────────────
    d = wb.create_sheet("Degerlendirme")
    tum = SUTUNLAR + DOLDURULACAK
    ince = Side(style="thin", color="D3D1C7")
    kenar = Border(left=ince, right=ince, top=ince, bottom=ince)

    for j, (_, baslik, gen) in enumerate(tum, start=1):
        h = d.cell(row=1, column=j, value=baslik)
        h.font = Font(name=YAZI, bold=True, color="FFFFFF", size=11)
        h.fill = PatternFill("solid", start_color=BASLIK_RENK)
        h.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        h.border = kenar
        d.column_dimensions[get_column_letter(j)].width = gen

    for i, (_, satir) in enumerate(s.iterrows(), start=2):
        for j, (alan, _, _) in enumerate(SUTUNLAR, start=1):
            v = satir.get(alan)
            if pd.isna(v):
                v = None
            c = d.cell(row=i, column=j, value=v)
            c.font = Font(name=YAZI, size=10)
            c.border = kenar
            c.alignment = Alignment(vertical="top", wrap_text=(alan == "ingredients_text"))
            if satir["oncelik"] == "ONCELIK":
                c.fill = PatternFill("solid", start_color=ONCELIK_RENK)
        for j in range(len(SUTUNLAR) + 1, len(tum) + 1):
            c = d.cell(row=i, column=j)
            c.fill = PatternFill("solid", start_color=DOLDUR_RENK)
            c.border = kenar
            c.font = Font(name=YAZI, size=10)

    nova_sut = get_column_letter(len(SUTUNLAR) + 1)
    emin_sut = get_column_letter(len(tum))
    dv = DataValidation(type="list", formula1='"1,2,3,4"', allow_blank=True, showDropDown=False)
    dv.error = "Yalnizca 1, 2, 3 veya 4 girilebilir."
    d.add_data_validation(dv)
    dv.add(f"{nova_sut}2:{nova_sut}{len(s) + 1}")

    dv2 = DataValidation(
        type="list", formula1='"Eminim,Kararsizim,Emin degilim"',
        allow_blank=True, showDropDown=False,
    )
    d.add_data_validation(dv2)
    dv2.add(f"{emin_sut}2:{emin_sut}{len(s) + 1}")

    d.freeze_panes = "D2"
    d.auto_filter.ref = f"A1:{get_column_letter(len(tum))}{len(s) + 1}"

    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    wb.save(CIKTI)


def main() -> None:
    s, anahtar = veri_hazirla()
    yaz(s)
    anahtar.to_parquet(ANAHTAR, index=False)

    print(f"urun            : {len(s):,}")
    print(f"oncelikli ornek : {(s['oncelik'] == 'ONCELIK').sum():,}")
    print(f"icerik listesi  : {s['ingredients_text'].notna().sum():,} dolu")
    print(f"\nform    : {CIKTI}")
    print(f"anahtar : {ANAHTAR.name}  (forma GIRMEDI)")
    print("\ncelisen cift dagilimi:")
    for c, n in s["cift"].value_counts().items():
        o = (s[s["cift"] == c]["oncelik"] == "ONCELIK").sum()
        print(f"  etiket {c[0]} -> model {c[-1]} : {n:>5,}  (oncelik {o})")


if __name__ == "__main__":
    main()
