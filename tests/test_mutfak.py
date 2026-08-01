"""Mutfak Bileseni Skoru davranis kilidi.

En onemli testler `test_yag_siralamasi` ve `test_seker_ayrim_yapmaz`.

Birincisi: yaglarin siralamasi beslenme kilavuzlariyla uyumlu olmali.
Formul degistirilir de zeytinyagi tereyagindan dusuk cikarsa test kirilir.

Ikincisi: sekerlerde AYRIM YAPMAMAK kasitli bir karar. WHO serbest
sekerleri esdeger sayiyor ve veri de bunu destekliyor (lif ortancasi
0,00 g; urunlerin %9'unda 1 g'dan fazla lif var). Biri "bala biraz
bonus verelim" diye formulu degistirirse bu test hatirlatir.
"""

from __future__ import annotations

import pandas as pd
import pytest

from src.mutfak import (
    DIGER_SKORU,
    SEKER_SKORU,
    TUZ_SKORU,
    alt_tip_belirle,
    mbs_df,
    mbs_hesapla,
)


# ─────────────────────────────────────────────────────────────────────────
# Alt tip belirleme
# ─────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "fat,sugars,sodium,beklenen",
    [
        (91.0, 0.0, 0.0, "yag"),      # zeytinyagi
        (0.0, 82.0, 0.0, "seker"),    # bal
        (0.0, 0.0, 39.0, "tuz"),      # sofra tuzu
        (0.0, 2.0, 0.0, "diger"),     # sirke
        (60.0, 60.0, 0.0, "yag"),     # ikisi de yuksekse yag oncelikli
    ],
)
def test_alt_tip(fat, sugars, sodium, beklenen):
    assert alt_tip_belirle(fat, sugars, sodium) == beklenen


# ─────────────────────────────────────────────────────────────────────────
# Yag -- asil ayirt edici eksen
# ─────────────────────────────────────────────────────────────────────────


def yag(doymus: float, toplam: float = 100.0) -> float:
    return mbs_hesapla(fat=toplam, doymus=doymus, sugars=0.0, sodium=0.0).mbs


def test_yag_siralamasi():
    """Beslenme kilavuzlarinin sirasi korunmali.

    Olculen doymus yag oranlari (n=13.575):
      kanola 0,074 · ayicicek 0,110 · zeytinyagi 0,145
      palm 0,493 · tereyag 0,688 · hindistan cevizi 0,920
    """
    kanola = yag(7.4)
    zeytin = yag(14.5)
    palm = yag(49.3)
    tereyag = yag(68.8)
    hindistan = yag(92.0)
    assert kanola > zeytin > palm > tereyag > hindistan


def test_doymus_yag_artinca_skor_duser():
    assert yag(10.0) > yag(50.0) > yag(90.0)


def test_yag_sinirlar_icinde():
    for d in (0.0, 25.0, 50.0, 75.0, 100.0):
        assert 0.0 <= yag(d) <= 100.0


def test_tamamen_doymus_yag_sifira_yakin():
    assert yag(100.0) == pytest.approx(0.0)


def test_hic_doymus_yag_yoksa_yuz():
    assert yag(0.0) == pytest.approx(100.0)


# ─────────────────────────────────────────────────────────────────────────
# Ayrim yapilmayan tipler -- kasitli
# ─────────────────────────────────────────────────────────────────────────


def test_seker_ayrim_yapmaz():
    """WHO serbest sekerleri esdeger sayiyor: bal, sofra sekeri, surup.

    Veri de destekliyor: seker grubunda lif ortancasi 0,00 g.
    Bu duz skor bir eksiklik degil, bilincli bir karar.
    """
    bal = mbs_hesapla(fat=0.0, doymus=0.0, sugars=82.0, sodium=0.0)
    sofra = mbs_hesapla(fat=0.0, doymus=0.0, sugars=100.0, sodium=0.0)
    surup = mbs_hesapla(fat=0.5, doymus=0.1, sugars=60.0, sodium=0.0)
    assert bal.mbs == sofra.mbs == surup.mbs == SEKER_SKORU


def test_tuz_ve_diger_duz():
    assert mbs_hesapla(0.0, 0.0, 0.0, 39.0).mbs == TUZ_SKORU
    assert mbs_hesapla(0.0, 0.0, 2.0, 0.0).mbs == DIGER_SKORU


# ─────────────────────────────────────────────────────────────────────────
# Eksik veri
# ─────────────────────────────────────────────────────────────────────────


def test_eksik_veri_skor_uretmez():
    """NBS'deki kural burada da gecerli: eksik veri sessizce skora donmez."""
    s = mbs_hesapla(fat=None, doymus=0.0, sugars=0.0, sodium=0.0)
    assert s.mbs is None
    assert s.aciklama == "eksik veri"


# ─────────────────────────────────────────────────────────────────────────
# Skaler ve vektorel ayni sonucu vermeli
# ─────────────────────────────────────────────────────────────────────────


def test_skaler_ve_vektorel_ayni():
    df = pd.DataFrame(
        {
            "fat_100g": [91.0, 0.0, 0.0, 0.0],
            "saturated-fat_100g": [14.5, 0.0, 0.0, 0.0],
            "sugars_100g": [0.0, 82.0, 0.0, 2.0],
            "sodium_100g": [0.0, 0.0, 39.0, 0.0],
        }
    )
    v = mbs_df(df)
    for i in range(len(df)):
        s = mbs_hesapla(
            df.loc[i, "fat_100g"],
            df.loc[i, "saturated-fat_100g"],
            df.loc[i, "sugars_100g"],
            df.loc[i, "sodium_100g"],
        )
        assert v.loc[i, "alt_tip"] == s.alt_tip
        assert v.loc[i, "mbs"] == pytest.approx(s.mbs)


def test_vektorel_eksik_veriyi_bos_birakir():
    df = pd.DataFrame(
        {
            "fat_100g": [None],
            "saturated-fat_100g": [1.0],
            "sugars_100g": [1.0],
            "sodium_100g": [1.0],
        }
    )
    assert pd.isna(mbs_df(df).loc[0, "mbs"])
