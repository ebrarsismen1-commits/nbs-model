"""Eksik lif tahmini hattinin davranisini kilitleyen testler.

En onemlisi test_biyolojik_sinir_asilmaz. Bir besin degeri tahmini fizige
uymak zorunda: 100 g urunde protein + yag + karbonhidrat zaten yer kapliyor,
lif kalanin uzerine cikamaz. Model bunu bilmiyor, kirpma katmani biliyor.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.eksik_veri import (
    KOMSU_YUMUSATMA,
    biyolojik_sinir,
    harmanla,
    konformal_esik,
    nbs_sapmasi,
)


# ─────────────────────────────────────────────────────────────────────────
# Biyolojik siniir
# ─────────────────────────────────────────────────────────────────────────


def test_biyolojik_sinir_asilmaz():
    """Lif, kalan kutlenin uzerine cikamaz."""
    df = pd.DataFrame({
        "proteins_100g": [10.0, 30.0, 0.0],
        "fat_100g": [20.0, 40.0, 0.0],
        "carbohydrates_100g": [30.0, 25.0, 0.0],
    })
    s = biyolojik_sinir(df)
    assert s[0] == pytest.approx(40.0)     # 100 - 60
    assert s[1] == pytest.approx(5.0)      # 100 - 95
    assert s[2] == pytest.approx(100.0)    # bos urun


def test_biyolojik_sinir_negatif_olmaz():
    """Toplam 100'u asiyorsa sinir sifira kirpilir, negatife inmez."""
    df = pd.DataFrame({
        "proteins_100g": [50.0], "fat_100g": [50.0], "carbohydrates_100g": [50.0],
    })
    assert biyolojik_sinir(df)[0] == 0.0


def test_biyolojik_sinir_eksik_degeri_sifir_sayar():
    """Eksik besin sinirlamaya katkida bulunmaz -- daha genis sinir verir.

    Muhafazakar yon bu: bilmedigimiz bir besin yuzunden lifi asiri
    kisitlamak, gercek lifi disarida birakabilirdi.
    """
    df = pd.DataFrame({
        "proteins_100g": [np.nan], "fat_100g": [10.0], "carbohydrates_100g": [10.0],
    })
    assert biyolojik_sinir(df)[0] == pytest.approx(80.0)


# ─────────────────────────────────────────────────────────────────────────
# Komsu harmani
# ─────────────────────────────────────────────────────────────────────────


def test_kardesi_yoksa_dogrudan_model():
    """Komsu bilgisi yoksa model tahmini aynen doner."""
    t = harmanla(np.array([3.0]), np.array([np.nan]), np.array([np.nan]))
    assert t[0] == pytest.approx(3.0)


def test_cok_kardes_komsuya_agirlik_verir():
    """n buyudukce komsu ortalamasina yaklasir."""
    az = harmanla(np.array([2.0]), np.array([8.0]), np.array([1.0]))
    cok = harmanla(np.array([2.0]), np.array([8.0]), np.array([1000.0]))
    assert az[0] < cok[0]
    assert cok[0] == pytest.approx(8.0, abs=0.05)


def test_harman_agirligi_formule_uyar():
    """agirlik = n / (n + K); K yumusatma sabiti."""
    n = 5.0
    t = harmanla(np.array([0.0]), np.array([10.0]), np.array([n]))
    beklenen = 10.0 * (n / (n + KOMSU_YUMUSATMA))
    assert t[0] == pytest.approx(beklenen)


def test_harman_iki_deger_arasinda_kalir():
    t = harmanla(np.array([2.0]), np.array([8.0]), np.array([3.0]))
    assert 2.0 <= t[0] <= 8.0


# ─────────────────────────────────────────────────────────────────────────
# Konformal esik
# ─────────────────────────────────────────────────────────────────────────


def test_konformal_esik_kapsamayi_tutar():
    """Esik, skorlarin en az (1-alfa)'sini kapsamali."""
    rng = np.random.default_rng(0)
    s = np.abs(rng.normal(size=10_000))
    q = konformal_esik(s, alfa=0.10)
    assert (s <= q).mean() >= 0.90


def test_konformal_esik_alfa_ile_daralir():
    rng = np.random.default_rng(0)
    s = np.abs(rng.normal(size=10_000))
    assert konformal_esik(s, alfa=0.20) < konformal_esik(s, alfa=0.05)


def test_konformal_esik_kucuk_ornekte_patlamaz():
    """n kucukken ceil((n+1)(1-alfa)) n'i asabilir; kirpilmali."""
    q = konformal_esik(np.array([1.0, 2.0, 3.0]), alfa=0.01)
    assert q == 3.0


# ─────────────────────────────────────────────────────────────────────────
# NBS cevrimi
# ─────────────────────────────────────────────────────────────────────────


def test_lif_hatasi_nbs_puanina_cevrilir():
    """Sifir hata sifir sapma; cevrim dogrusal ve artan."""
    assert nbs_sapmasi(0.0) == 0.0
    assert nbs_sapmasi(2.0) == pytest.approx(2 * nbs_sapmasi(1.0))
    assert nbs_sapmasi(1.6) == pytest.approx(1.22, abs=0.05)
