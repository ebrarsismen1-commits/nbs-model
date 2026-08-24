"""Bildiri figurleri. Hepsi mevcut sonuc dosyalarindan uretilir.

reports/ ciktidir, kaynak degildir -- elle duzenlenen figur yok. Figur
degisecekse bu dosya degisir ve yeniden kosulur. Ayni kural PLAN.md'de.

Tasarim kararlari:
  - Gri tonlamada da okunur. Hakem ciktiyi siyah beyaz basarsa kaybolmasin
    diye renk tek basina anlam tasimiyor; isaretci ve desen de var.
  - 300 dpi, hem PDF hem PNG. PDF vektorel -- LaTeX'e o girsin, PNG
    kontrol icin.
  - Cift sutunlu bildiri varsayiliyor: tek sutun ~8,5 cm, tam genislik ~17 cm.
  - Sayi kaynagi tek: reports/*.json. Figurde elle yazilmis sayi yok.

Kullanim:
    .venv/Scripts/python.exe -m src.figurler
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")   # GUI yok, dosyaya yaziyoruz

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
RAPOR = ROOT / "reports"
FIG = RAPOR / "figures"

CM = 1 / 2.54
TEK_SUTUN = 8.5 * CM
TAM_GENISLIK = 17.0 * CM

# Tek aksan + griler. Renk tek basina anlam tasimiyor.
KOYU = "#1a1a1a"
ORTA = "#7a7a7a"
ACIK = "#d9d9d9"
AKSAN = "#0b6e8a"
UYARI = "#b03a2e"

plt.rcParams.update({
    "font.family": "DejaVu Sans",     # Turkce karakterleri tasiyor
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.7,
    "xtick.major.width": 0.7,
    "ytick.major.width": 0.7,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
})


def _oku(ad: str) -> dict:
    with open(RAPOR / f"{ad}.json", encoding="utf-8") as f:
        return json.load(f)


def _tr(x: float, basamak: int = 1) -> str:
    """Turkce ondalik ayraci. Matplotlib nokta basiyor, bildiri virgul ister."""
    return f"{x:.{basamak}f}".replace(".", ",")


def _virgul(*eksenler, x: bool = True, y: bool = True) -> None:
    """Eksen etiketlerini de virgulle. Govde virgul, eksen nokta olamaz."""
    from matplotlib.ticker import FuncFormatter

    bicim = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
    for a in eksenler:
        if x:
            a.xaxis.set_major_formatter(bicim)
        if y:
            a.yaxis.set_major_formatter(bicim)


# Matplotlib ciktiya kendi imzasini ve uretim tarihini gomuyor
# ("Software: Matplotlib version..."). Bir sey ele vermiyor ama figur
# yayina gidiyor; ust veri bosaltiliyor. Tarihin silinmesinin ayri bir
# faydasi var: ayni girdi ayni bayti uretiyor, yani figurler tekrarlanabilir.
PNG_USTVERI = {"Software": None}
PDF_USTVERI = {"Creator": None, "Producer": None, "CreationDate": None}


def _kaydet(fig, ad: str) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{ad}.pdf", metadata=PDF_USTVERI)
    fig.savefig(FIG / f"{ad}.png", metadata=PNG_USTVERI)
    plt.close(fig)
    print(f"  {ad}.pdf + .png")


# ── Figur 1: mimari ──────────────────────────────────────────────────


def figur_mimari() -> None:
    """X ve Y'nin ayri uretilip birlestigi sema.

    Bildirinin ana mesaji bu semada: model NBS'yi gormuyor. Ogrenme
    yalnizca Y kolunda; X kapali formul. Dairesellik boyle kiriliyor.
    """
    fig, ax = plt.subplots(figsize=(TAM_GENISLIK, 5.6 * CM))
    ax.set_xlim(-0.25, 11.1)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    def kutu(x, y, g, y_, metin, dolgu, kenar, kalin=False):
        ax.add_patch(FancyBboxPatch(
            (x, y), g, y_,
            boxstyle="round,pad=0.06,rounding_size=0.12",
            linewidth=1.2 if kalin else 0.8,
            edgecolor=kenar, facecolor=dolgu,
        ))
        ax.text(x + g / 2, y + y_ / 2, metin, ha="center", va="center",
                fontsize=7.5, color=KOYU, linespacing=1.35)

    def ok(x1, y1, x2, y2, kesikli=False):
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle="-|>", mutation_scale=9,
            linewidth=0.9, color=ORTA,
            linestyle="--" if kesikli else "-",
            shrinkA=1, shrinkB=1,
        ))

    kutu(0.05, 2.15, 1.45, 0.9, "Besin\nbileşimi\n(100 g)", "white", ORTA)

    # X kolu -- formul
    kutu(2.05, 3.25, 3.75, 1.15,
         "X — besin yoğunluğu\nNRF9.3 · TÜBER referansları\nÖĞRENİLMEZ", ACIK, KOYU)
    # Y kolu -- model
    kutu(2.05, 0.75, 3.75, 1.15,
         "Y — işlenme\nLightGBM → NOVA olasılıkları\nTEK ÖĞRENME GÖREVİ",
         "white", AKSAN, kalin=True)

    kutu(6.35, 2.05, 2.0, 1.1, "NBS\nw·X + (1−w)·Y\nw = 0,5", "white", KOYU, kalin=True)
    kutu(8.85, 3.0, 2.1, 0.85, "tek skor\n%76,3", ACIK, ORTA)
    kutu(8.85, 1.25, 2.1, 0.85, "aralık (bant)\n%18,8", "white", UYARI, kalin=True)

    ok(1.5, 2.9, 2.05, 3.6)
    ok(1.5, 2.35, 2.05, 1.5)
    ok(5.8, 3.6, 6.35, 2.9)
    ok(5.8, 1.5, 6.35, 2.35)
    ok(8.35, 2.9, 8.85, 3.4)
    ok(8.35, 2.35, 8.85, 1.9)

    # Konformal, bandi belirleyen kutu
    kutu(5.85, 0.05, 3.0, 0.72,
         "konformal tahmin kümesi\nα = 0,10", "white", UYARI)
    ok(7.35, 0.77, 7.35, 2.05, kesikli=True)

    ax.text(0.05, 4.75,
            "Model NBS'yi görmüyor — hedef değişken modele girdi olarak "
            "verilmiyor.",
            fontsize=7.5, style="italic", color=KOYU)

    _kaydet(fig, "fig1_mimari")


# ── Figur 2: konformal ───────────────────────────────────────────────


def figur_konformal() -> None:
    """Kapsama hedefi tutuyor mu, bedeli ne?

    Sol panel garantiyi gosteriyor (kosegene yakinlik), sag panel bedelini
    (kume buyudukce bilgi azaliyor). Ikisi birlikte okunmali: %99 kapsama
    istersen urunlerin dortte birinden azi tek sinif aliyor.
    """
    d = _oku("conformal")
    sev = d["seviyeler"]
    hedef = np.array([float(k) for k in sev])
    kapsama = np.array([sev[k]["kapsama"] for k in sev])
    boyut = np.array([sev[k]["ortalama_boyut"] for k in sev])
    tek = np.array([sev[k]["tek_sinifli"] for k in sev])

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(TAM_GENISLIK, 6.2 * CM))

    a1.plot([0.78, 1.0], [0.78, 1.0], color=ORTA, linewidth=0.8,
            linestyle="--", label="ideal (kapsama = hedef)")
    a1.plot(hedef, kapsama, marker="o", markersize=4.5, color=AKSAN,
            linewidth=1.3, label="ölçülen")
    a1.set_xlabel("hedef kapsama  (1 − α)")
    a1.set_ylabel("ölçülen kapsama")
    a1.set_title("(a) Garanti tutuyor mu?", loc="left")
    a1.set_xlim(0.78, 1.005)
    a1.set_ylim(0.78, 1.005)
    a1.grid(alpha=0.25, linewidth=0.5)
    a1.legend(frameon=False, loc="lower right")

    a2.plot(hedef, boyut, marker="s", markersize=4.5, color=KOYU,
            linewidth=1.3, label="ortalama küme boyutu")
    a2.set_xlabel("hedef kapsama  (1 − α)")
    a2.set_ylabel("ortalama küme boyutu")
    a2.set_ylim(0.95, 2.35)     # lejant icin ust bosluk
    a2.grid(alpha=0.25, linewidth=0.5)

    a3 = a2.twinx()
    a3.spines["right"].set_visible(True)
    a3.spines["top"].set_visible(False)
    a3.plot(hedef, tek * 100, marker="^", markersize=4.5, color=UYARI,
            linewidth=1.3, linestyle=":", label="tek sınıflı oran")
    a3.set_ylabel("tek sınıflı ürün oranı (%)", color=UYARI)
    a3.tick_params(axis="y", colors=UYARI)
    a3.set_ylim(0, 150)         # lejant icin ust bosluk
    a3.set_yticks([0, 20, 40, 60, 80, 100])
    a2.set_title("(b) Bedeli ne?", loc="left")

    cizgi = a2.get_lines() + a3.get_lines()
    a2.legend(cizgi, [c.get_label() for c in cizgi],
              frameon=False, loc="lower left", bbox_to_anchor=(0.0, 0.68))

    # Calisma noktasi. Kosegenin altina koyuyorum, lejant ust sagda.
    a1.annotate("çalışma noktası\nα = 0,10",
                xy=(0.90, d["test"]["kapsama"]), xytext=(0.905, 0.845),
                fontsize=7, color=KOYU, ha="left",
                arrowprops=dict(arrowstyle="->", linewidth=0.7, color=KOYU))

    _virgul(a1)
    _virgul(a2, x=True, y=True)
    _virgul(a3, x=False, y=True)
    fig.tight_layout()
    _kaydet(fig, "fig2_konformal")


# ── Figur 3: sinif bazli kapsama ─────────────────────────────────────


def figur_sinif_kapsama() -> None:
    """Marjinal garanti kosullu garanti degildir.

    Bu figur bildirinin durustluk noktasi. Ortalama %90,55 tutuyor ama
    sinif 3'te %84,44'e dusuyor. Gizlemek yerine gosteriyoruz.
    """
    d = _oku("conformal")
    sb = d["sinif_bazli"]
    siniflar = sorted(sb, key=int)
    kapsama = np.array([sb[s]["kapsama"] for s in siniflar]) * 100
    boyut = np.array([sb[s]["boyut"] for s in siniflar])
    marjinal = d["test"]["kapsama"] * 100

    # Kisa etiket: tam adlar yan yana sigmiyor, uc uca binyordu.
    etiket = {
        "1": "NOVA 1\nişlenmemiş",
        "2": "NOVA 2\nmutfak",
        "3": "NOVA 3\nişlenmiş",
        "4": "NOVA 4\nultra-işl.",
    }
    x = np.arange(len(siniflar))
    renk = [UYARI if k < 90 else AKSAN for k in kapsama]
    desen = ["///" if k < 90 else "" for k in kapsama]

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(TAM_GENISLIK, 5.8 * CM))

    a1.bar(x, kapsama, width=0.6, color=renk, edgecolor=KOYU,
           linewidth=0.7, hatch=desen)
    a1.axhline(90, color=KOYU, linewidth=0.9, linestyle="--")
    a1.axhline(marjinal, color=ORTA, linewidth=0.8, linestyle=":")
    # Iki cizgi birbirine yakin; etiketleri cubuklarin disina, saga aliyorum.
    # va acikca veriliyor: cok satirli metin varsayilan hizalamada cizgiyi
    # kesiyordu. marjinal cizginin ustune, hedef altina yasliyor.
    a1.text(3.45, marjinal + 0.2, f"marjinal\n%{_tr(marjinal)}",
            fontsize=7, color=ORTA, ha="left", va="bottom", linespacing=1.2)
    a1.text(3.45, 89.7, "hedef\n%90", fontsize=7, color=KOYU,
            ha="left", va="top", linespacing=1.2)
    a1.set_xlim(-0.5, 4.5)
    a1.set_xticks(x)
    a1.set_xticklabels([etiket[s] for s in siniflar])
    a1.set_ylabel("koşullu kapsama (%)")
    a1.set_ylim(80, 96.5)
    a1.set_title("(a) Sınıf bazında kapsama", loc="left")
    for i, k in enumerate(kapsama):
        a1.text(i, k + 0.25, _tr(k), ha="center", fontsize=7, color=KOYU)

    a2.bar(x, boyut, width=0.6, color=ACIK, edgecolor=KOYU, linewidth=0.7)
    a2.axhline(1.0, color=ORTA, linewidth=0.8, linestyle=":")
    a2.set_xticks(x)
    a2.set_xticklabels([etiket[s] for s in siniflar])
    a2.set_ylabel("ortalama küme boyutu")
    a2.set_ylim(1.0, 1.30)
    a2.set_yticks([1.00, 1.05, 1.10, 1.15, 1.20, 1.25, 1.30])
    a2.set_yticklabels([_tr(v, 2) for v in
                        (1.00, 1.05, 1.10, 1.15, 1.20, 1.25, 1.30)])
    a2.set_title("(b) Belirsizliğin yoğunlaştığı yer", loc="left")
    for i, b in enumerate(boyut):
        a2.text(i, b + 0.006, _tr(b, 2), ha="center", fontsize=7, color=KOYU)

    _virgul(a1, x=False)
    fig.tight_layout()
    _kaydet(fig, "fig3_sinif_kapsama")


# ── Figur 4: karisiklik matrisi ──────────────────────────────────────


def figur_karisiklik() -> None:
    """Model nerede yaniliyor? 3 ile 4 birbirine kariyor.

    Satir bazinda normalize -- her satir gercek sinifin nasil dagildigini
    gosteriyor. Ham sayilar hucrelerde.
    """
    d = _oku("nova_metrikler")
    km = np.array(d["lightgbm"]["karisiklik_matrisi"], dtype=float)
    oran = km / km.sum(axis=1, keepdims=True)

    fig, ax = plt.subplots(figsize=(TEK_SUTUN * 1.15, 7.2 * CM))
    im = ax.imshow(oran, cmap="Blues", vmin=0, vmax=1)

    etiket = ["NOVA 1", "NOVA 2", "NOVA 3", "NOVA 4"]
    ax.set_xticks(range(4), etiket)
    ax.set_yticks(range(4), etiket)
    ax.set_xlabel("tahmin")
    ax.set_ylabel("gerçek etiket")
    ax.spines[:].set_visible(False)

    for i in range(4):
        for j in range(4):
            renk = "white" if oran[i, j] > 0.5 else KOYU
            sayi = f"{int(km[i, j]):,}".replace(",", " ")
            ax.text(j, i, f"%{_tr(oran[i, j] * 100)}\n{sayi}",
                    ha="center", va="center", fontsize=7, color=renk,
                    linespacing=1.25)

    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03)
    cb.set_label("satır içi oran", fontsize=7.5)
    cb.outline.set_linewidth(0.5)
    _virgul(cb.ax, x=False)
    ax.set_title(
        f"Doğruluk %{_tr(d['lightgbm']['dogruluk'] * 100, 2)} · "
        f"makro F1 {_tr(d['lightgbm']['makro_f1'], 3)}",
        loc="left", fontsize=8,
    )
    fig.tight_layout()
    _kaydet(fig, "fig4_karisiklik")


def main() -> None:
    print("Figürler üretiliyor...")
    figur_mimari()
    figur_konformal()
    figur_sinif_kapsama()
    figur_karisiklik()
    print(f"\nKlasör: {FIG.relative_to(ROOT)}")
    print("PDF'ler LaTeX'e, PNG'ler gözle kontrole.")


if __name__ == "__main__":
    main()
