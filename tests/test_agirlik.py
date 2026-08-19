"""Agirlik secim kuralinin davranisini kilitleyen testler.

En onemlisi test_normalize_etmeden_zayif_eksen_hep_kaybeder. Katki sayisi
Nutri-Score'dan zaten daha zayif bir sinyal; ham korelasyonlari
karsilastirsaydim maksimin her zaman guclu ekseni secerdi ve "denge"
olcumu bir sey olcmemis olurdu.
"""

from __future__ import annotations

import numpy as np

from src.agirlik import maksimin, uyum_egrisi


def test_maksimin_kesisim_noktasini_bulur():
    """Iki normalize egri kesistigi yerde en zayif eksen en yuksektir."""
    ws = np.linspace(0.0, 1.0, 101)
    b = ws.copy()              # w arttikca artan eksen
    i = 1.0 - ws               # w arttikca azalan eksen
    w, deger = maksimin(b, i, ws)
    assert abs(w - 0.5) < 0.02
    assert deger > 0.49


def test_normalize_etmeden_zayif_eksen_hep_kaybeder():
    """Zayif eksen kendi olceginde degerlendirilmezse denge kaymali.

    b'nin tavani 1,0, i'nin tavani 0,2. Normalize edilmeseydi minimum
    her zaman i olurdu ve cozum i'nin tepesine (w=0) cakilirdi.
    """
    ws = np.linspace(0.0, 1.0, 101)
    b = ws.copy()
    i = 0.2 * (1.0 - ws)
    w, _ = maksimin(b, i, ws)
    assert abs(w - 0.5) < 0.02, "normalizasyon calismiyor, zayif eksen bastirdi"


def test_uyum_egrisi_uclarda_kendi_eksenini_verir():
    """w=1 sadece X'i, w=0 sadece Y'yi tasir."""
    rng = np.random.default_rng(0)
    n = 2000
    x = rng.normal(size=n)
    y = rng.normal(size=n)
    ws = np.array([0.0, 1.0])
    # dis olcutler: biri tam X, digeri tam Y
    b, i = uyum_egrisi(x, y, x, y, ws)
    assert b[1] > 0.99 and b[0] < 0.1      # X olcutu w=1'de tavan
    assert i[0] > 0.99 and i[1] < 0.1      # Y olcutu w=0'da tavan


def test_egri_uzunlugu_izgarayla_ayni():
    rng = np.random.default_rng(1)
    n = 500
    x, y = rng.normal(size=n), rng.normal(size=n)
    ws = np.arange(0.0, 1.01, 0.1)
    b, i = uyum_egrisi(x, y, x + y, x - y, ws)
    assert len(b) == len(ws) and len(i) == len(ws)


def test_maksimin_duz_egride_ilk_tepeyi_secer():
    """Dejenere durum: iki eksen de sabitse kural patlamamali."""
    ws = np.linspace(0.0, 1.0, 11)
    b = np.full_like(ws, 0.5)
    i = np.full_like(ws, 0.5)
    w, deger = maksimin(b, i, ws)
    assert 0.0 <= w <= 1.0
    assert abs(deger - 1.0) < 1e-9
