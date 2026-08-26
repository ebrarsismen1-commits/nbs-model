"""Etiket ayristiricisinin davranisini kilitleyen testler.

En onemlisi test_porsiyon_sutunu_reddedilir. Turkiye etiketlerinde 100 g ve
porsiyon sutunlari yan yana; porsiyon degeri okunursa skor SESSIZCE yanlis
cikar. Sayi makul gorunur, kimse fark etmez. Bilinmeyen sutunu reddetmek,
yanlis sutunu kullanmaktan iyidir.
"""

from __future__ import annotations

import pytest

from service.etiket import ayristir

TIPIK = """
Besin Değerleri
100 g için
Enerji 480 kcal
Yağ 24,0 g
  bunun doymuş yağ 11,5 g
Karbonhidrat 58,0 g
  bunun şekerler 32,0 g
Lif 2,4 g
Protein 6,8 g
Tuz 0,75 g
"""


# ─────────────────────────────────────────────────────────────────────────
# 100 g / porsiyon ayrimi
# ─────────────────────────────────────────────────────────────────────────


def test_yuz_gram_dogrulanir():
    s = ayristir(TIPIK)
    assert s.yuz_gram_dogrulandi
    assert s.skorlanabilir


def test_porsiyon_sutunu_reddedilir():
    """100 g dogrulanamiyor ve porsiyon goruluyorsa deger kullanilmaz."""
    s = ayristir("Porsiyon başına\nProtein 3,2 g\nLif 1,1 g\nTuz 0,4 g")
    assert not s.skorlanabilir
    assert s.besinler == {}
    assert any("porsiyon" in u for u in s.uyari)


def test_yuz_gram_yoksa_uyarilir():
    s = ayristir("Protein 6,8 g\nLif 2,4 g")
    assert not s.yuz_gram_dogrulandi
    assert any("100 g" in u for u in s.uyari)


# ─────────────────────────────────────────────────────────────────────────
# Tuz -> sodyum
# ─────────────────────────────────────────────────────────────────────────


def test_tuz_sodyuma_cevrilir():
    """Etikette tuz yazar, formul sodyum ister. sodyum = tuz / 2,5"""
    s = ayristir(TIPIK)
    assert s.besinler["sodium_100g"] == pytest.approx(0.75 / 2.5)
    assert "salt_100g" not in s.besinler
    assert any("sodyum" in u for u in s.uyari)


def test_sodyum_varsa_tuzdan_turetilmez():
    s = ayristir("100 g için\nSodyum 0,30 g\nTuz 0,75 g\n"
                 "Protein 5 g\nLif 2 g\nbunun doymuş yağ 1 g\nbunun şekerler 3 g")
    assert s.besinler["sodium_100g"] == pytest.approx(0.30)


# ─────────────────────────────────────────────────────────────────────────
# Ondalik ve karakter varyasyonlari
# ─────────────────────────────────────────────────────────────────────────


def test_virgul_ve_nokta_ayni_sayi():
    a = ayristir("100 g\nProtein 6,8 g")
    b = ayristir("100 g\nProtein 6.8 g")
    assert a.besinler["proteins_100g"] == b.besinler["proteins_100g"] == 6.8


def test_ocr_bosluklu_ondalik():
    """OCR '6,8' yerine '6, 8' dokebiliyor."""
    s = ayristir("100 g\nProtein 6, 8 g")
    assert s.besinler["proteins_100g"] == pytest.approx(6.8)


def test_turkce_karakter_bozulmasi_yakalanir():
    """OCR 'ş' yerine 's', 'ğ' yerine 'g' okuyabiliyor."""
    s = ayristir("100 g icin\nbunun sekerler 32,0 g\nYag 24,0 g")
    assert s.besinler["sugars_100g"] == pytest.approx(32.0)
    assert s.besinler["fat_100g"] == pytest.approx(24.0)


def test_ingilizce_etiket():
    s = ayristir("per 100 g\nEnergy 480 kcal\nFat 24 g\nof which saturates 11.5 g\n"
                 "Carbohydrate 58 g\nof which sugars 32 g\nFibre 2.4 g\n"
                 "Protein 6.8 g\nSalt 0.75 g")
    assert s.skorlanabilir
    assert s.besinler["saturated-fat_100g"] == pytest.approx(11.5)


# ─────────────────────────────────────────────────────────────────────────
# Uzun desen kisadan once
# ─────────────────────────────────────────────────────────────────────────


def test_doymus_yag_toplam_yagla_karismaz():
    s = ayristir(TIPIK)
    assert s.besinler["fat_100g"] == pytest.approx(24.0)
    assert s.besinler["saturated-fat_100g"] == pytest.approx(11.5)


def test_sekerler_karbonhidratla_karismaz():
    s = ayristir(TIPIK)
    assert s.besinler["carbohydrates_100g"] == pytest.approx(58.0)
    assert s.besinler["sugars_100g"] == pytest.approx(32.0)


# ─────────────────────────────────────────────────────────────────────────
# Biyolojik gecerlilik
# ─────────────────────────────────────────────────────────────────────────


def test_imkansiz_deger_atilir():
    """OCR nokta kacirinca 6,8 -> 68 degil 680 olabiliyor."""
    s = ayristir("100 g\nProtein 680 g\nLif 2,4 g")
    assert "proteins_100g" not in s.besinler
    assert any("imkansiz" in u for u in s.uyari)


def test_enerji_siniri_ayri():
    """Enerji kcal, 100 g sinirina tabi degil ama 900'u de asamaz."""
    s = ayristir("100 g\nEnerji 480 kcal")
    assert s.besinler["energy-kcal_100g"] == pytest.approx(480)
    s2 = ayristir("100 g\nEnerji 4800 kcal")
    assert "energy-kcal_100g" not in s2.besinler


# ─────────────────────────────────────────────────────────────────────────
# Eksik okuma
# ─────────────────────────────────────────────────────────────────────────


def test_eksik_besin_bildirilir():
    s = ayristir("100 g\nProtein 6,8 g\nYağ 24 g")
    assert not s.skorlanabilir
    assert "fiber_100g" in s.eksik
    assert "sugars_100g" in s.eksik


def test_bos_metin_patlamaz():
    s = ayristir("")
    assert s.besinler == {}
    assert len(s.eksik) == 5
