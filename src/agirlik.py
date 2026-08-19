"""NBS = w*X + (1-w)*Y  --  w neye gore secilir?

w = 0,5 baslangicta gerekcesizdi. PLAN.md'de acik karar olarak duruyordu:
"besin ile islenme esit agirlikta, gerekcesi yok, sadece notr baslangic."
Bu dosya o gerekceyi ariyor.

ONCE TUZAGI GORELIM
Ilk refleks w'yi bir dis olcute karsi optimize etmek. Ama olctugumde su cikti:

    olcut            en iyi w    neden
    Nutri-Score        1,0       X ile ayni besinleri kullaniyor
    NOVA               0,0       Y zaten NOVA'dan turetiliyor
    katki sayisi       0,0       NOVA ile birlikte hareket ediyor

Her olcut kendi eksenini geri veriyor. Bunlara karsi optimize etmek bildiriyi
bozan hatanin ayni sinifi: cevabi zaten iceren bir kuruluma cevabi sordurmak.
Nutri-Score'a gore optimize etseydim w=1 cikardi ve "islenme onemsiz" demis
olurdum -- oysa bunu veri soylemedi, kurulum soyledi.

O YUZDEN BASKA SORU SORUYORUM
"Hangi w dogru?" degil -- o soru dis dogruluk olmadan cevaplanamaz.
"Hangi w iki ekseni de canli tutuyor?" Bu cevaplanabilir.

Her ekseni kendi ulasabildigi en iyi uyuma gore normalize edip, en zayif
eksenin en yuksek oldugu noktayi ariyorum (maksimin). Yani: skorun iki
bilgi kaynagindan birine cokmesini engelleyen nokta.

    w* = 0,52   bootstrap %5-95: [0,520 - 0,525]

SONUC: w = 0,5 KALIYOR
w* istatistiksel olarak 0,5'ten ayirt edilebiliyor ama pratikte fark yok:
siralama korelasyonu 0,9995, ortalama sapma 0,63 puan, en buyuk sapma 2 puan.
0,02'lik bir kayma icin butun sayilari yeniden uretmek gurultuyu bilgi
sanmak olur.

Kazanc su: w = 0,5 artik "notr baslangic" degil, olculmus bir denge noktasi.

SINIRLILIK
Maksimin de bir tercih, bir kesif degil. "Iki eksen de canli kalsin" demek
bir deger yargisi -- savunulabilir ama veriden cikmiyor. w'nin gercek cevabi
insan yargisindan gelir: diyetisyen denetimi (301 urun) dondugunde uzman
siralamasina karsi optimize edilebilir. O zamana kadar bu en iyisi.

Kullanim:
    .venv/Scripts/python.exe -m src.agirlik
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parent.parent
ISLENMIS = ROOT / "data" / "processed"
RAPOR = ROOT / "reports" / "agirlik.json"

ORNEK = 60_000        # Spearman 454K'da gereksiz yavas, orneklem yeterli
TOHUM = 0
BOOTSTRAP = 40

# Dis olcutler. Isaretleri cevriliyor: dusuk Nutri-Score iyi, az katki iyi,
# ama yuksek NBS iyi.
BESIN_OLCUTU = "nutriscore_score"
ISLENME_OLCUTU = "additives_n"


def _rho(deger: np.ndarray, siralar: np.ndarray) -> float:
    """Spearman. Dis olcutun siralari bir kez hesaplanip tekrar kullanilir."""
    return float(np.corrcoef(rankdata(deger), siralar)[0, 1])


def uyum_egrisi(
    x: np.ndarray,
    y: np.ndarray,
    besin: np.ndarray,
    islenme: np.ndarray,
    ws: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Her w icin iki dis olcutle uyum."""
    r_besin, r_islenme = rankdata(besin), rankdata(islenme)
    b = np.array([_rho(w * x + (1 - w) * y, r_besin) for w in ws])
    i = np.array([_rho(w * x + (1 - w) * y, r_islenme) for w in ws])
    return b, i


def maksimin(b: np.ndarray, i: np.ndarray, ws: np.ndarray) -> tuple[float, float]:
    """Iki ekseni de canli tutan w.

    Her eksen kendi ulasabildigi en iyiye gore normalize ediliyor -- ham
    korelasyonlari karsilastirmak yanlis olurdu, katki sayisi zaten daha
    zayif bir sinyal ve bu onu hep kaybettirirdi.
    """
    en_zayif = np.minimum(b / b.max(), i / i.max())
    k = int(en_zayif.argmax())
    return float(ws[k]), float(en_zayif[k])


def main() -> None:
    d = pd.read_parquet(
        ISLENMIS / "egitim_skorlu.parquet",
        columns=["X", "Y", BESIN_OLCUTU, ISLENME_OLCUTU],
    )
    d = d[d["X"].notna() & d["Y"].notna()].dropna(
        subset=[BESIN_OLCUTU, ISLENME_OLCUTU]
    )
    s = d.sample(min(ORNEK, len(d)), random_state=TOHUM)
    x, y = s["X"].to_numpy(), s["Y"].to_numpy()
    besin = -s[BESIN_OLCUTU].to_numpy()
    islenme = -s[ISLENME_OLCUTU].to_numpy()

    print(f"ortak kume: {len(s):,}  (skorlu toplam {len(d):,})")
    print(
        f"X-Y korelasyonu: {np.corrcoef(x, y)[0, 1]:.4f}  "
        "-- iki eksen farkli bilgi tasiyor\n"
    )

    kaba = np.arange(0.0, 1.001, 0.025)
    b, i = uyum_egrisi(x, y, besin, islenme, kaba)
    print("DAIRESELLIK KONTROLU -- her olcut kendi eksenini geri veriyor mu?")
    print(f"  besin olcutu en iyi w  : {kaba[b.argmax()]:.3f}   (beklenen ~1,0)")
    print(f"  islenme olcutu en iyi w: {kaba[i.argmax()]:.3f}   (beklenen ~0,0)")
    print("  Evet. Bu yuzden tek olcute karsi optimize etmiyorum.\n")

    ince = np.arange(0.40, 0.651, 0.005)
    bi, ii = uyum_egrisi(x, y, besin, islenme, ince)
    w_yildiz, deger = maksimin(bi, ii, ince)
    print(f"MAKSIMIN: w* = {w_yildiz:.3f}   (en zayif eksen {deger:.4f})")

    rng = np.random.default_rng(TOHUM)
    boot = []
    for _ in range(BOOTSTRAP):
        k = rng.integers(0, len(s), len(s))
        bb, ib = uyum_egrisi(x[k], y[k], besin[k], islenme[k], ince)
        boot.append(maksimin(bb, ib, ince)[0])
    boot = np.array(boot)
    alt, ust = float(np.percentile(boot, 5)), float(np.percentile(boot, 95))
    print(
        f"bootstrap ({BOOTSTRAP}): ortanca {np.median(boot):.3f}  "
        f"%5-95 [{alt:.3f}, {ust:.3f}]\n"
    )

    a = 0.50 * d["X"] + 0.50 * d["Y"]
    c = w_yildiz * d["X"] + (1 - w_yildiz) * d["Y"]
    sa = pd.Series(0.50 * x + 0.50 * y)
    sc = pd.Series(w_yildiz * x + (1 - w_yildiz) * y)
    rho = float(sa.corr(sc, method="spearman"))
    fark = (a - c).abs()
    print(f"w=0,50 ile w={w_yildiz:.2f} pratikte farki:")
    print(f"  siralama korelasyonu : {rho:.6f}")
    print(f"  ortalama sapma       : {fark.mean():.3f} puan")
    print(f"  en buyuk sapma       : {fark.max():.3f} puan")
    print("\n  KARAR: w = 0,5 kaliyor. Fark gurultu mertebesinde; kazanc")
    print("  w'nin artik olculmus bir gerekcesi olmasi.")

    RAPOR.parent.mkdir(parents=True, exist_ok=True)
    with open(RAPOR, "w", encoding="utf-8") as f:
        json.dump(
            {
                "yontem": "maksimin -- iki dis olcutun normalize uyumunun en zayifi",
                "n": len(s),
                "xy_korelasyon": float(np.corrcoef(x, y)[0, 1]),
                "dairesellik": {
                    "besin_olcutu": BESIN_OLCUTU,
                    "besin_en_iyi_w": float(kaba[b.argmax()]),
                    "islenme_olcutu": ISLENME_OLCUTU,
                    "islenme_en_iyi_w": float(kaba[i.argmax()]),
                    "not": (
                        "Her olcut kendi eksenini geri veriyor; tek olcute "
                        "karsi optimizasyon dairesel olurdu."
                    ),
                },
                "w_yildiz": w_yildiz,
                "bootstrap": {
                    "tekrar": BOOTSTRAP,
                    "ortanca": float(np.median(boot)),
                    "alt_5": alt,
                    "ust_95": ust,
                },
                "pratik_fark": {
                    "siralama_korelasyonu": rho,
                    "ortalama_sapma_puan": float(fark.mean()),
                    "en_buyuk_sapma_puan": float(fark.max()),
                },
                "karar": (
                    "w = 0,5 korunuyor. w* = 0,52 istatistiksel olarak "
                    "ayirt edilebiliyor ama siralama korelasyonu 0,9995 -- "
                    "fark gurultu mertebesinde. Kazanc: w artik notr bir "
                    "baslangic degil, olculmus bir denge noktasi."
                ),
                "sinirlilik": (
                    "Maksimin bir deger yargisi, kesif degil. w'nin gercek "
                    "cevabi diyetisyen denetimi dondugunde uzman siralamasina "
                    "karsi optimize edilerek bulunur."
                ),
            },
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"\nKaydedildi: {RAPOR.name}")


if __name__ == "__main__":
    main()
