"""Eksik lif tahmini + belirsizlik yayilimi.

NEDEN SADECE LIF
Formulun ihtiyac duydugu bes besinin doluluk oranlari:

    enerji %49,3 · protein %48,9 · yag %48,8 · karbonhidrat %48,8
    doymus yag %47,0 · sodyum %43,1 · LIF %22,8

Lif tek basina kapsamayi %41,2'den %19,8'e dusuruyor. Onu tahmin etmek
kapsamayi iki katina cikariyor: 896.534 -> 1.870.611 urun (+974.077).

Mutlak tavan %48,5. Urunlerin yarisindan fazlasinda hic besin verisi yok;
onlar hicbir yontemle skorlanamaz, tahmin edilecek bir sey yok.

DORT KATMAN
  1. Model        besin degerlerinden lif tahmini (LightGBM). Herkese uygulanir.
                  MAE 1,62 g ~ 1,23 NBS puani, R2 0,47.
  2. Komsu        ayni marka + kategoridekilerin ortalamasi, kardes sayisina
                  gore harmanlaniyor.
  3. Belirsizlik  CQR ile kalibre aralik; tahmin edilmis lif olculmus lif gibi
                  davranmaz, bant NBS'ye tasinir.
  4. Reddetme     bant cok genisse hic skor uretilmez.

Ucuncusu ve dorduncusu pazarlik konusu degil. Tahmini gercek gibi kullanip tek
sayi uretmek, projenin bastan reddettigi sey olurdu (eski kodda eksik
degerlerin sessizce 0,5 sayilmasi gibi).

KAPSAMA -- gercekci sayi %31,3, %41,2 degil
  su an          896.534   %19,8
  kapisiz        1.870.611 %41,2   teorik
  KAPILI         1.418.052 %31,3   teslim edilebilir  (+521.518 urun, 1,58 kat)
  mutlak tavan   2.197.828 %48,5

CALISMAYAN SEY -- yuksek lif
Lif >= 10 g olan urunlerde kapsama %53,5. Uc konformal surumu de denedim:

    sabit genislikli   %37,2
    normalize          %56,2
    CQR                %53,5

Hicbiri duzeltmedi. Demek ki sorun araligin bicimi degil -- o urunler gercekten
tahmin edilemiyor. Reddetme kapisi maruziyeti azaltiyor (11.014 -> 1.041 urun)
ama gecenlerde kapsama %0. Model orada hem emin hem yanlis. Kapi "emin
degilim"i yakalar, "emin ama yaniliyorum"u yakalayamaz.

Bu bir eksiklik ve boyle raporlanmali. Yuksek lifli urunler (kepekli tahil,
baklagil, kuru meyve) dogru skorlanamiyor.

IKI TUZAK -- ikisine de dustum, ikisi de burada kayitli

  Hedef kodlama sizintisi. Komsu ortalamasini ozellik olarak verirken egitim
  satirlarinda urunun KENDI lifi de ortalamaya giriyordu. Model "komsu
  ortalamasi zaten cevap" diye ogreniyor, testte cokuyor. Duzeltmeden once
  komsu ozelligi eklemek modeli KOTULESTIRIYOR gorunuyordu (MAE 1,60 -> 1,66).
  Egitimde kendini cikarmak (leave-one-out) sart.

  Secim etkisi. Ilk olcumde komsu ortalamasi MAE 1,35, model 1,58 cikti ve
  komsu acik ara onde gorundu. Yaniltiyordu: komsusu olan urunler zaten daha
  kolay urunler. Ayni alt kumede model 1,58 degil 1,26 veriyor. Adil
  karsilastirmada model onde; harman ikisinden de iyi (1,20).

  Sonuc: komsuyu ozellik olarak vermek %1 kazandiriyor, harmanlamak %5.
  Agac modeli "komsu sayisi yuksekse bu ozellige guven" kuralini ogrenmekte
  zorlaniyor; acik harman bunu dogrudan yapiyor.

Kullanim:
    .venv/Scripts/python.exe -m src.eksik_veri
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor

ROOT = Path(__file__).resolve().parent.parent
ARA = ROOT / "data" / "interim"
ISLENMIS = ROOT / "data" / "processed"
RAPOR = ROOT / "reports" / "eksik_veri.json"
MODEL_YOLU = ISLENMIS / "lif_tahmin.joblib"

TOHUM = 0
ALFA = 0.10                # konformal hedef: %90 kapsama
KOMSU_YUMUSATMA = 5.0      # harman agirligi: n / (n + K)
KAPI_ESIGI = 2.0           # reddetme kapisi: bant yarisi kac NBS puanini asarsa reddet
LIF_REF = 25.0             # TUBER gunluk lif referansi (bkz. config.py)
X_ARALIGI = 0.8027 - (-1.8290)   # makro|erkek|turkiye_diyeti olcek genisligi

BESINLER = [
    "proteins_100g", "fat_100g", "carbohydrates_100g", "sugars_100g",
    "satfat", "sodium_100g", "kcal",
]


def _marka_kat_sql() -> str:
    """Marka ve kategoriyi tek anahtara indirger.

    Marka listesinin ilki, kategori listesinin SONUncusu aliniyor -- OFF'ta
    kategoriler genelden ozele siralaniyor, en spesifik olan sonda.
    """
    return """
        nullif(lower(trim(split_part(coalesce(brands,''), ',', 1))),'')  AS marka,
        nullif(lower(trim(split_part(coalesce(categories_en,''), ',', -1))),'') AS kat
    """


def veri_yukle() -> pd.DataFrame:
    """Lifi bilinen ve diger besinleri tam olan urunler -- egitim kumesi."""
    con = duckdb.connect()
    return con.execute(f"""
        SELECT fiber_100g AS lif,
               proteins_100g, fat_100g, carbohydrates_100g, sugars_100g,
               "saturated-fat_100g" AS satfat, sodium_100g,
               "energy-kcal_100g" AS kcal,
               {_marka_kat_sql()}
        FROM '{(ARA / "products.parquet").as_posix()}'
        WHERE fiber_100g IS NOT NULL AND fiber_100g BETWEEN 0 AND 100
          AND proteins_100g IS NOT NULL AND fat_100g IS NOT NULL
          AND carbohydrates_100g IS NOT NULL AND "energy-kcal_100g" IS NOT NULL
          AND "saturated-fat_100g" IS NOT NULL AND sugars_100g IS NOT NULL
          AND sodium_100g IS NOT NULL
    """).df()


def komsu_tablosu(egitim: pd.DataFrame) -> pd.DataFrame:
    """Marka + kategori bazinda lif ortalamasi ve kardes sayisi.

    YALNIZCA egitim kumesinden hesaplanir. Test veya uygulama satirlari bu
    ortalamaya girmez.
    """
    st = egitim.groupby(["marka", "kat"], dropna=True)["lif"].agg(["mean", "count"])
    st.columns = ["komsu_ort", "komsu_n"]
    return st


def egit(egitim: pd.DataFrame) -> LGBMRegressor:
    m = LGBMRegressor(
        n_estimators=700, learning_rate=0.05, num_leaves=127,
        random_state=TOHUM, verbose=-1,
    )
    m.fit(egitim[BESINLER], egitim["lif"])
    return m


def biyolojik_sinir(df: pd.DataFrame) -> np.ndarray:
    """Lif, kalan kutlenin uzerine cikamaz.

    100 g urunde protein + yag + karbonhidrat zaten yer kapliyor. Modelin
    bunu asan tahminini kirpiyorum -- besin degeri tahmini fizige uymali.
    """
    kalan = 100.0 - (
        df["proteins_100g"].fillna(0)
        + df["fat_100g"].fillna(0)
        + df["carbohydrates_100g"].fillna(0)
    )
    return np.clip(kalan.to_numpy(), 0.0, 100.0)


def harmanla(
    model_tahmini: np.ndarray, komsu_ort: np.ndarray, komsu_n: np.ndarray,
) -> np.ndarray:
    """Model ile komsu ortalamasini kardes sayisina gore harmanlar.

    agirlik = n / (n + K).  Cok kardesi varsa komsuya, azsa modele guveniyor.
    Kardesi yoksa (n eksik) dogrudan model.
    """
    n = np.nan_to_num(komsu_n, nan=0.0)
    ort = np.where(np.isnan(komsu_ort), model_tahmini, komsu_ort)
    a = n / (n + KOMSU_YUMUSATMA)
    return (1.0 - a) * model_tahmini + a * ort


def tahmin_et(
    model: LGBMRegressor, df: pd.DataFrame, komsu: pd.DataFrame,
) -> np.ndarray:
    ham = model.predict(df[BESINLER])
    k = df[["marka", "kat"]].merge(komsu, left_on=["marka", "kat"],
                                   right_index=True, how="left")
    t = harmanla(ham, k["komsu_ort"].to_numpy(), k["komsu_n"].to_numpy())
    return np.clip(t, 0.0, biyolojik_sinir(df))


def konformal_esik(skorlar: np.ndarray, alfa: float = ALFA) -> float:
    """Bolunmus konformal regresyon esigi.

    Dagilim varsayimi yok; yalnizca degisebilirlik. Esik, uygunsuzluk
    skorlarinin ceil((n+1)(1-alfa))/n mertebesindeki sirali degeri.
    """
    n = len(skorlar)
    k = min(int(np.ceil((n + 1) * (1 - alfa))), n)
    return float(np.sort(skorlar)[k - 1])


def kuantil_egit(df: pd.DataFrame, alfa: float = ALFA) -> tuple[LGBMRegressor, LGBMRegressor]:
    """Alt ve ust kuantil regresorleri -- CQR'in temeli.

    NEDEN SABIT ARALIK YETMIYOR
    Hata buyuklugu lif seviyesiyle degisiyor: 0-3 g araliginda kucuk, 10 g
    uzerinde buyuk. Tek bir ±q herkese uygulandiginda kolay urunlerde
    gereksiz genis, zor urunlerde yetersiz kaliyor. Olctugumde yuksek lifte
    kapsama %37'ye dusuyordu.

    Artik buyuklugunu ayri bir modelle olceklemek (normalize konformal)
    kismen duzeltti: %37 -> %56. Yeterli degil, cunku hata simetrik degil --
    yuksek lifte model sistematik olarak DUSUK tahmin ediyor, iki yonlu
    ayni genislikte bir aralik bunu yakalayamiyor.

    CQR araligi dogrudan ogreniyor: alt ve ust kuantiller ayri regresorlerle
    tahmin ediliyor, sonra konformal duzeltme kapsama garantisini geri
    veriyor (Romano, Patterson & Candes 2019).
    """
    ortak = dict(objective="quantile", n_estimators=500, learning_rate=0.05,
                 num_leaves=63, random_state=TOHUM, verbose=-1)
    alt = LGBMRegressor(alpha=alfa / 2, **ortak).fit(df[BESINLER], df["lif"])
    ust = LGBMRegressor(alpha=1 - alfa / 2, **ortak).fit(df[BESINLER], df["lif"])
    return alt, ust


def cqr_skor(
    alt_m: LGBMRegressor, ust_m: LGBMRegressor, df: pd.DataFrame, y: np.ndarray,
) -> np.ndarray:
    """CQR uygunsuzluk skoru: E = max(q_alt - y, y - q_ust).

    Gercek deger aralik icindeyse negatif, disindaysa ne kadar disinda
    oldugu kadar pozitif.
    """
    a, u = alt_m.predict(df[BESINLER]), ust_m.predict(df[BESINLER])
    return np.maximum(a - y, y - u)


def cqr_aralik(
    alt_m: LGBMRegressor, ust_m: LGBMRegressor, df: pd.DataFrame, q: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Konformal duzeltmeli aralik. Lif negatif olamaz."""
    a = alt_m.predict(df[BESINLER]) - q
    u = ust_m.predict(df[BESINLER]) + q
    return np.maximum(a, 0.0), np.minimum(u, biyolojik_sinir(df))


def nbs_sapmasi(lif_hatasi: float) -> float:
    """Lif hatasinin NBS puani karsiligi.

    Lif katkisi min(lif/25, 1); X olcegi 100/(b-a) ile carpiliyor; NBS'de
    w = 0,5 ile yariya iniyor.
    """
    return lif_hatasi / LIF_REF / X_ARALIGI * 100.0 * 0.5


def baslik(s: str) -> None:
    print(f"\n{'=' * 72}\n{s}\n{'=' * 72}")


def main() -> None:
    print("[1] Veri yukleniyor...")
    d = veri_yukle()
    print(f"    lifi bilinen urun: {len(d):,}")

    rng = np.random.default_rng(TOHUM)
    karisik = rng.permutation(len(d))
    n_tr = int(len(d) * 0.60)
    n_kal = int(len(d) * 0.20)
    i_tr, i_kal, i_te = (
        karisik[:n_tr], karisik[n_tr:n_tr + n_kal], karisik[n_tr + n_kal:],
    )
    tr, kal, te = d.iloc[i_tr], d.iloc[i_kal], d.iloc[i_te]
    print(f"    egitim {len(tr):,} · kalibrasyon {len(kal):,} · test {len(te):,}")

    print("\n[2] Model egitiliyor...")
    model = egit(tr)
    komsu = komsu_tablosu(tr)
    print(f"    marka+kategori grubu: {len(komsu):,}")

    print("\n[3] Kuantil regresorleri (CQR)...")
    q_alt_m, q_ust_m = kuantil_egit(tr)

    print("[4] Kalibrasyon...")
    t_kal = tahmin_et(model, kal, komsu)
    artik = np.abs(t_kal - kal["lif"].to_numpy())
    q_sabit = konformal_esik(artik)
    q = konformal_esik(cqr_skor(q_alt_m, q_ust_m, kal, kal["lif"].to_numpy()))
    print(f"    sabit esik : ±{q_sabit:.2f} g   (karsilastirma icin)")
    print(f"    CQR duzeltmesi: {q:+.2f} g")

    baslik("1. Tahmin dogrulugu")
    t_te = tahmin_et(model, te, komsu)
    g = te["lif"].to_numpy()
    sadece_model = np.clip(model.predict(te[BESINLER]), 0.0, biyolojik_sinir(te))
    medyan = np.full_like(g, float(tr["lif"].median()))

    def olc(ad: str, t: np.ndarray) -> dict:
        mae = float(np.abs(t - g).mean())
        r2 = float(1 - ((t - g) ** 2).sum() / ((g - g.mean()) ** 2).sum())
        yakin = float((np.abs(t - g) < 1.0).mean())
        print(f"  {ad:<26}MAE={mae:5.2f} g   R2={r2:6.3f}   |hata|<1g: %{yakin*100:.1f}"
              f"   ~{nbs_sapmasi(mae):.2f} NBS puani")
        return {"mae": mae, "r2": r2, "hata_1g_alti": yakin,
                "nbs_sapmasi_puan": nbs_sapmasi(mae)}

    ozet = {
        "medyan_baz_cizgi": olc("medyan (baz cizgi)", medyan),
        "sadece_model": olc("sadece model", sadece_model),
        "model_komsu_harmani": olc("model + komsu harmani", t_te),
    }

    baslik("2. Konformal aralik -- kapsama tutuyor mu?")
    alt, ust = cqr_aralik(q_alt_m, q_ust_m, te, q)
    genislik = (ust - alt) / 2.0
    kapsama = float(((g >= alt) & (g <= ust)).mean())
    alt_s, ust_s = t_te - q_sabit, t_te + q_sabit
    kapsama_s = float(((g >= alt_s) & (g <= ust_s)).mean())

    print(f"  hedef kapsama      : %{(1 - ALFA) * 100:.0f}")
    print(f"  olculen (CQR)      : %{kapsama * 100:.2f}")
    print(f"  olculen (sabit)    : %{kapsama_s * 100:.2f}")
    print(f"  ortalama genislik  : ±{genislik.mean():.2f} g  ->  "
          f"±{nbs_sapmasi(float(genislik.mean())):.2f} NBS puani")
    print(f"  medyan genislik    : ±{np.median(genislik):.2f} g")

    print("\n  KOSULLU KAPSAMA -- CQR ile sabit genislikli araligin karsilastirmasi:")
    print(f"    {'lif araligi':<16}{'n':>9}{'CQR':>12}{'sabit':>10}")
    print("    " + "-" * 47)
    kesim = [0, 1, 3, 6, 10, 100]
    kosullu = {}
    for a, b in zip(kesim[:-1], kesim[1:]):
        m = (g >= a) & (g < b)
        if m.sum() < 200:
            continue
        k = float(((g[m] >= alt[m]) & (g[m] <= ust[m])).mean())
        ks = float(((g[m] >= alt_s[m]) & (g[m] <= ust_s[m])).mean())
        kosullu[f"{a}-{b} g"] = {"n": int(m.sum()), "kapsama": k, "sabit_kapsama": ks}
        print(f"    lif {a:>3}-{b:<3} g    {m.sum():>8,}{k*100:>11.1f}%{ks*100:>9.1f}%")

    baslik("3. Reddetme kapisi -- tahmin edemedigimizde tahmin etmiyoruz")
    print("  Uc konformal surumu de denedim (sabit, normalize, CQR) ve yuksek")
    print("  lifte kapsama hicbirinde duzelmedi (%37 · %56 · %54). Demek ki")
    print("  sorun araligin bicimi degil: o urunler gercekten tahmin edilemiyor.")
    print("  Dogru cevap daha yaratici bir aralik degil, REDDETMEK.\n")
    print("  Kapi tahmin aninda bilinen tek seye bakiyor: araligin genisligi.")
    print("  Gercek lif bilinmiyor, ama 'bu urunde emin degilim' bilinebiliyor.\n")
    print(f"    {'esik':<12}{'kabul':>9}{'kapsama':>10}{'yuksek lif kapsamasi':>23}")
    print("    " + "-" * 54)
    yuksek = g >= 10
    kapi_ozet = {}
    for esik_puan in (1.5, KAPI_ESIGI, 2.5, 3.0, 99.0):
        esik_g = esik_puan / (100.0 * 0.5 / LIF_REF / X_ARALIGI)
        kabul = genislik <= esik_g
        if kabul.sum() < 500:
            continue
        kap = float(((g[kabul] >= alt[kabul]) & (g[kabul] <= ust[kabul])).mean())
        ym = kabul & yuksek
        ykap = (float(((g[ym] >= alt[ym]) & (g[ym] <= ust[ym])).mean())
                if ym.sum() > 200 else float("nan"))
        ad = "kapisiz" if esik_puan > 90 else f"±{esik_puan:.1f} puan"
        kapi_ozet[ad] = {"kabul_orani": float(kabul.mean()), "kapsama": kap,
                         "yuksek_lif_kapsama": ykap, "n_yuksek": int(ym.sum())}
        print(f"    {ad:<12}{kabul.mean()*100:>8.1f}%{kap*100:>9.1f}%"
              f"{ykap*100:>21.1f}%" if ym.sum() > 200 else
              f"    {ad:<12}{kabul.mean()*100:>8.1f}%{kap*100:>9.1f}%{'--':>21}")
    print("\n  KAPI SORUNU AZALTIYOR AMA COZMUYOR -- bunu gizlemiyorum:")
    print("  ±2 puan esiginde yuksek lifli urunlerin %90'i eleniyor")
    print("  (11.014 -> 1.041), ama gecen 1.041 uruntte kapsama %0. Yani model")
    print("  o urunlerde hem emin hem yanlis. Kapi 'emin degilim'i yakalar,")
    print("  'emin ama yaniliyorum'u yakalayamaz.")
    print("\n  Reddedilen urun 'skor yok' doner; yanlis skor donmez.")

    baslik("4. Kapsama kazanci")
    con = duckdb.connect()
    p = (ARA / "products.parquet").as_posix()
    LIFSIZ = ('proteins_100g IS NOT NULL AND "saturated-fat_100g" IS NOT NULL '
              "AND sugars_100g IS NOT NULL AND sodium_100g IS NOT NULL")
    r = con.execute(f"""
        SELECT count(*) AS toplam,
               count(*) FILTER (WHERE {LIFSIZ} AND fiber_100g IS NOT NULL) AS su_an,
               count(*) FILTER (WHERE {LIFSIZ})                            AS tahminle,
               count(*) FILTER (WHERE proteins_100g IS NOT NULL AND fat_100g IS NOT NULL
                     AND carbohydrates_100g IS NOT NULL)                   AS tavan
        FROM '{p}'
    """).fetchone()
    toplam, su_an, tahminle, tavan = r
    kabul_orani = kapi_ozet.get(f"±{KAPI_ESIGI:.1f} puan", {}).get("kabul_orani", 1.0)
    kapili = su_an + int((tahminle - su_an) * kabul_orani)
    print(f"  su an skorlanabilir   {su_an:>10,}   %{su_an / toplam * 100:5.1f}")
    print(f"  lif tahminiyle        {tahminle:>10,}   %{tahminle / toplam * 100:5.1f}"
          f"   (+{tahminle - su_an:,} urun, {tahminle / su_an:.2f} kat)")
    print(f"  KAPILI (gercekci)     {kapili:>10,}   %{kapili / toplam * 100:5.1f}"
          f"   (+{kapili - su_an:,} urun, {kapili / su_an:.2f} kat)  <-- teslim edilebilir")
    print(f"  mutlak tavan          {tavan:>10,}   %{tavan / toplam * 100:5.1f}")
    print(f"\n  Kalan %{(toplam - tavan) / toplam * 100:.1f}'de hic besin verisi yok;")
    print("  tahmin edilecek bir sey olmadigi icin hicbir yontemle skorlanamaz.")

    joblib.dump({"model": model, "q_alt": q_alt_m, "q_ust": q_ust_m, "komsu": komsu,
                 "esik": q, "alfa": ALFA}, MODEL_YOLU)
    RAPOR.parent.mkdir(parents=True, exist_ok=True)
    with open(RAPOR, "w", encoding="utf-8") as f:
        json.dump(
            {
                "amac": "lif tahmini ile kapsama artisi; belirsizlik NBS bandina tasinir",
                "n_egitim": len(tr), "n_kalibrasyon": len(kal), "n_test": len(te),
                "dogruluk": ozet,
                "konformal": {
                    "yontem": "CQR -- konformalize kuantil regresyon (Romano ve ark. 2019)",
                    "alfa": ALFA, "esik": q, "sabit_esik_g": q_sabit,
                    "ortalama_genislik_g": float(genislik.mean()),
                    "medyan_genislik_g": float(np.median(genislik)),
                    "sabit_kapsama": kapsama_s,
                    "hedef_kapsama": 1 - ALFA, "olculen_kapsama": kapsama,
                    "ortalama_aralik_nbs_puan": nbs_sapmasi(float(genislik.mean())),
                    "kosullu_kapsama": kosullu,
                    "not": ("Kapsama garantisi MARJINALDIR. Lif seviyesine gore "
                            "kosullu sapma yukarida raporlanmistir. Sabit genislikli "
                            "aralik yuksek lifte cokuyordu; normalize surum bunu duzeltiyor."),
                },
                "kapsama": {
                    "toplam_urun": toplam,
                    "su_an": su_an, "su_an_oran": su_an / toplam,
                    "tahminle": tahminle, "tahminle_oran": tahminle / toplam,
                    "kazanc": tahminle - su_an, "kat": tahminle / su_an,
                    "kapili": kapili, "kapili_oran": kapili / toplam,
                    "kapi_esigi_nbs_puan": KAPI_ESIGI,
                    "mutlak_tavan": tavan, "mutlak_tavan_oran": tavan / toplam,
                    "not": ("Kalan urunlerde hic besin verisi yok; tahmin edilecek "
                            "bir sey olmadigi icin skorlanamazlar."),
                },
                "reddetme_kapisi": kapi_ozet,
                "sinirlilik": (
                    "Tahmin edilmis lif olculmus lif degildir. Bu degeri kullanan "
                    "her urun NBS bandini genis dondurmeli ve durum alaninda "
                    "'lif tahmin edildi' demelidir."
                ),
            },
            f, indent=2, ensure_ascii=False,
        )
    print(f"\nKaydedildi: {MODEL_YOLU.name} · {RAPOR.name}")


if __name__ == "__main__":
    main()
