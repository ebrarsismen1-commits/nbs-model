"""Veri sozlesmesi.

Bu testler bir sinif hatayi kapatiyor: FORMULE GIREN AMA FILTREDE
OLMAYAN BESIN.

Yasanmis hali: biyolojik gecerlilik filtresi protein, yag, karbonhidrat,
seker, lif, tuz ve doymus yagi kontrol ediyordu ama SODYUMU atliyordu.
Sodyum X formulunun sinirlanan besinlerinden biri. Sonuc: 58 urunde
sodyum gram yerine miligram girilmis degerler (6180 g/100g) modele girdi
ve salt/sodium korelasyonu 0,168 gorundu -- gercek deger 0,987.

Asagidaki test formuldeki her besinin filtrede oldugunu dogruluyor.
Formule yeni besin eklenip filtre guncellenmezse kiriliyor.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from src import dataset as D
from src.nbs import SINIRLANAN, TESVIK_MAKRO

ISLENMIS = Path(__file__).resolve().parent.parent / "data" / "processed"


# ─────────────────────────────────────────────────────────────────────────
# Filtre kapsami -- sinif hatayi kapatan test
# ─────────────────────────────────────────────────────────────────────────


def _filtrelenen_kolonlar() -> set[str]:
    """GECERLI ifadesinde adi gecen kolonlar."""
    return set(re.findall(r'"?([a-z][a-z\-_]*_100g)"?', D.GECERLI))


@pytest.mark.parametrize("besin", TESVIK_MAKRO + SINIRLANAN)
def test_formuldeki_her_besin_filtrede(besin: str):
    """X formulune giren her besinin gecerlilik siniri olmali.

    Aksi halde biyolojik olarak imkansiz bir deger skora dogrudan girer.
    """
    assert besin in _filtrelenen_kolonlar(), (
        f"'{besin}' X formulunde kullaniliyor ama GECERLI filtresinde yok. "
        "Sinirsiz bir besin, imkansiz degerlerle skoru bozar."
    )


def test_sodyum_siniri_fiziksel():
    """Saf sofra tuzu agirlikca %39,3 sodyum -- ust sinir bunun uzerinde
    olmali ama 100'e kadar gitmemeli."""
    m = re.search(r"sodium_100g BETWEEN (\d+) AND (\d+)", D.GECERLI)
    assert m, "sodium_100g icin sinir tanimli degil"
    alt, ust = int(m.group(1)), int(m.group(2))
    assert alt == 0
    assert 39 <= ust <= 50, f"sodyum ust siniri {ust} -- fiziksel olarak ~40 olmali"


def test_makro_toplami_sinirli():
    """protein + yag + karbonhidrat 100 g'i asamaz."""
    assert "proteins_100g + fat_100g + carbohydrates_100g" in D.GECERLI


# ─────────────────────────────────────────────────────────────────────────
# Uretilmis veri -- dosya varsa kontrol edilir
# ─────────────────────────────────────────────────────────────────────────

veri_var = pytest.mark.skipif(
    not (ISLENMIS / "egitim.parquet").exists(),
    reason="egitim.parquet yok; once python -m src.dataset",
)


@pytest.fixture(scope="module")
def egitim():
    import pandas as pd

    return pd.read_parquet(ISLENMIS / "egitim.parquet")


@veri_var
def test_bolme_kolonu_var(egitim):
    assert set(egitim["split"].unique()) == {"train", "val", "test"}


@veri_var
def test_nova_yalnizca_1_4(egitim):
    assert set(egitim["nova_group"].unique()) <= {1, 2, 3, 4}


@veri_var
def test_tuz_sodyum_tutarli(egitim):
    """Tanim geregi tuz = sodyum x 2,5. Korelasyon 0,95'in altina duserse
    birim hatasi geri gelmis demektir."""
    kor = egitim["salt_100g"].corr(egitim["sodium_100g"])
    assert kor > 0.95, (
        f"salt/sodium korelasyonu {kor:.4f}. Tanim geregi ~1,0 olmali; "
        "dusukse birim hatasi (mg/g) iceren kayitlar filtreden geciyor."
    )


@veri_var
def test_biyolojik_olarak_imkansiz_deger_yok(egitim):
    for kolon in TESVIK_MAKRO + SINIRLANAN:
        seri = egitim[kolon].dropna()
        assert (seri >= 0).all(), f"{kolon} negatif deger iceriyor"
        ust = 40 if kolon == "sodium_100g" else 100
        assert (seri <= ust).all(), f"{kolon} {ust} ustu deger iceriyor"


@veri_var
def test_grup_sizintisi_yok(egitim):
    """Ayni marka birden fazla bolmede olamaz."""
    gruplar = D.grup_anahtari(egitim)
    tasan = egitim.groupby(gruplar)["split"].nunique()
    assert (tasan == 1).all(), f"{(tasan > 1).sum()} grup birden fazla bolmede"
