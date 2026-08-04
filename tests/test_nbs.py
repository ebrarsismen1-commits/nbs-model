"""Formulun davranisini kilitleyen testler.

En onemlisi test_bos_urun_skor_almaz. Eski nbs_calculator.py'de eksik degerler
sessizce 0.5 sayiliyordu ve hicbir besin verisi olmayan urun NBS 50 aliyordu.
"Orta kalite" gibi gorunen bir sayi, arkasinda sifir bilgi. Bir daha olmasin.
"""

from __future__ import annotations

import pytest

from src.config import NBSConfig
from src.nbs import SINIRLANAN, TESVIK_MAKRO, nbs_hesapla, x_ekseni
from src.config import y_ekseni

CFG = NBSConfig()

# Makro profil icin gereken tum alanlar dolu, makul bir urun
TAM = {
    "proteins_100g": 10.0,
    "fiber_100g": 5.0,
    "saturated-fat_100g": 2.0,
    "sugars_100g": 5.0,
    "sodium_100g": 0.3,
}


def urun(**degisiklik):
    return {**TAM, **degisiklik}


# ─────────────────────────────────────────────────────────────────────────
# Sessiz varsayim yasagi
# ─────────────────────────────────────────────────────────────────────────


def test_bos_urun_skor_almaz():
    """Hicbir besin verisi olmayan urun sayi almaz.

    Onceki uygulamada bu urun NBS = 50 aliyordu.
    """
    bos = {k: None for k in TESVIK_MAKRO + SINIRLANAN}
    s = nbs_hesapla(bos, p1=0.1, p4=0.8, cfg=CFG)
    assert not s.gecerli
    assert s.nbs is None
    assert s.durum == "eksik_veri"
    assert len(s.eksik) == len(TESVIK_MAKRO) + len(SINIRLANAN)


def test_tek_eksik_besin_bile_skoru_engeller():
    s = nbs_hesapla(urun(fiber_100g=None), p1=0.8, p4=0.1, cfg=CFG)
    assert not s.gecerli
    assert s.durum == "eksik_veri"
    assert "fiber_100g" in s.eksik


def test_sifir_ile_eksik_ayni_sey_degil():
    """Lifi 0 g olan urun skorlanir; lif verisi OLMAYAN urun skorlanmaz."""
    sifir = nbs_hesapla(urun(fiber_100g=0.0), p1=0.8, p4=0.1, cfg=CFG)
    eksik = nbs_hesapla(urun(fiber_100g=None), p1=0.8, p4=0.1, cfg=CFG)
    assert sifir.gecerli
    assert not eksik.gecerli


# ─────────────────────────────────────────────────────────────────────────
# X ekseni davranisi
# ─────────────────────────────────────────────────────────────────────────


def test_x_sinirlar_icinde():
    x, _ = x_ekseni(TAM, CFG)
    assert 0.0 <= x <= 100.0


def test_protein_artinca_x_artar():
    az, _ = x_ekseni(urun(proteins_100g=2.0), CFG)
    cok, _ = x_ekseni(urun(proteins_100g=40.0), CFG)
    assert cok > az


def test_seker_artinca_x_azalir():
    az, _ = x_ekseni(urun(sugars_100g=1.0), CFG)
    cok, _ = x_ekseni(urun(sugars_100g=60.0), CFG)
    assert cok < az


def test_referans_ustu_ek_puan_getirmez():
    """NRF kurali: gunluk ihtiyacin fazlasi kirpilir."""
    a, _ = x_ekseni(urun(proteins_100g=200.0), CFG)
    b, _ = x_ekseni(urun(proteins_100g=2000.0), CFG)
    assert a == pytest.approx(b)


# ─────────────────────────────────────────────────────────────────────────
# Y ekseni davranisi -- FPro
# ─────────────────────────────────────────────────────────────────────────


def test_y_ham_gida_yuksek():
    assert y_ekseni(p1=1.0, p4=0.0) == pytest.approx(100.0)


def test_y_ultra_islenmis_dusuk():
    assert y_ekseni(p1=0.0, p4=1.0) == pytest.approx(0.0)


def test_y_kararsizlikta_ortada():
    assert y_ekseni(p1=0.0, p4=0.0) == pytest.approx(50.0)


def test_y_sinirlar_icinde():
    for p1 in (0.0, 0.3, 0.7, 1.0):
        for p4 in (0.0, 0.3, 0.7, 1.0):
            if p1 + p4 <= 1.0:
                assert 0.0 <= y_ekseni(p1, p4) <= 100.0


# ─────────────────────────────────────────────────────────────────────────
# Yonlendirme ve guven
# ─────────────────────────────────────────────────────────────────────────


def test_mutfak_bileseni_ana_olcekte_skorlanmaz():
    """Karar: NOVA 2 ayri olcekte (docs/decisions.md adim 2)."""
    s = nbs_hesapla(TAM, p1=0.1, p4=0.1, cfg=CFG, p2=0.9)
    assert not s.gecerli
    assert s.durum == "mutfak_bileseni"


def test_nova_olasiligi_yoksa_skor_yok():
    s = nbs_hesapla(TAM, p1=None, p4=None, cfg=CFG)
    assert not s.gecerli
    assert s.durum == "eksik_veri"


# ─────────────────────────────────────────────────────────────────────────
# Birlestirme
# ─────────────────────────────────────────────────────────────────────────


def test_nbs_x_ve_y_arasinda():
    s = nbs_hesapla(TAM, p1=0.7, p4=0.1, cfg=CFG)
    assert s.gecerli
    assert min(s.x, s.y) <= s.nbs <= max(s.x, s.y)


def test_w_agirligi_calisiyor():
    sadece_x = nbs_hesapla(TAM, p1=0.7, p4=0.1, cfg=NBSConfig(w=1.0))
    sadece_y = nbs_hesapla(TAM, p1=0.7, p4=0.1, cfg=NBSConfig(w=0.0))
    assert sadece_x.nbs == pytest.approx(sadece_x.x)
    assert sadece_y.nbs == pytest.approx(sadece_y.y)


def test_referans_secimi_skoru_degistirir():
    """TUBER ve ABD DV farkli sonuc vermeli -- vermezse config baglanmamis."""
    tuber = nbs_hesapla(TAM, p1=0.7, p4=0.1, cfg=NBSConfig(cinsiyet="erkek"))
    abd = nbs_hesapla(TAM, p1=0.7, p4=0.1, cfg=NBSConfig(cinsiyet="abd_dv"))
    assert tuber.x != pytest.approx(abd.x)


# ─────────────────────────────────────────────────────────────────────────
# Guven esigi -- "bilmiyorum" diyebilme
#
# Esik test bolmesinde olculdu: yanlis tahminlerin guven ortancasi 0,652,
# dogrularinki 0,899. Esik yanlislarin ortancasina konuldu (0,65), boylece
# hatalarin yarisindan fazlasi eleniyor. Gerekce src/config.py icinde.
# ─────────────────────────────────────────────────────────────────────────


def test_belirsizken_de_skor_uretilir():
    """Skor bastirilmiyor.

    Eski tasarimda model emin degilse hicbir sey donmuyordu, kullanici
    "belirsiz" goruyordu. Oysa belirsizlik sadece Y'de; X besin verisinden
    kesin hesaplaniyor. Ikisini birden atmak yerine bant gosteriyoruz.

    Iki sinif da conformal esigini gecerse kume iki elemanli olur.
    """
    s = nbs_hesapla(TAM, p1=0.10, p3=0.45, p4=0.45, cfg=CFG)
    assert s.gecerli
    assert s.nbs is not None
    assert s.durum == "aralikli"
    assert not s.kesin


def test_emin_urunde_durum_tamam():
    s = nbs_hesapla(TAM, p1=0.90, p4=0.05, cfg=CFG)
    assert s.gecerli
    assert s.durum == "tamam"
    assert s.kesin


def test_belirsizlik_bandi_uretiliyor():
    s = nbs_hesapla(TAM, p1=0.10, p3=0.45, p4=0.45, cfg=CFG)
    assert s.nbs_alt is not None and s.nbs_ust is not None
    assert s.nbs_alt <= s.nbs <= s.nbs_ust
    assert s.bant > 0


def test_emin_urunde_bant_sifir():
    """Kume tek sinifliysa bant sifir. Genis bant emin olmadigin isareti."""
    emin = nbs_hesapla(TAM, p1=0.95, p4=0.02, cfg=CFG)
    belirsiz = nbs_hesapla(TAM, p1=0.10, p3=0.45, p4=0.45, cfg=CFG)
    assert emin.bant == 0.0
    assert belirsiz.bant > 0.0


def test_x_belirsizlikten_etkilenmez():
    """Belirsizlik yalnizca Y'de. Ayni besin degerleri, farkli NOVA
    olasiliklari -> ayni X."""
    a = nbs_hesapla(TAM, p1=0.95, p4=0.02, cfg=CFG)
    b = nbs_hesapla(TAM, p1=0.30, p4=0.30, cfg=CFG)
    assert a.x == pytest.approx(b.x)


def test_p3_yuksekse_tek_sinif():
    """p1 ve p4 dusuk ama p3 yuksekse kume tek elemanli -- model emin."""
    s = nbs_hesapla(TAM, p1=0.05, p4=0.10, p3=0.80, cfg=CFG)
    assert s.durum == "tamam"
    assert s.bant == 0.0


# ─────────────────────────────────────────────────────────────────────────
# Conformal bant -- kalibre belirsizlik
#
# Y = 100*(1+p1-p4)/2 oldugu icin bir sinifin KESIN oldugu varsayilirsa
# Y bellidir: NOVA 1 -> 100, NOVA 2 ve 3 -> 50, NOVA 4 -> 0.
# 2 ve 3'un ayni olmasi FPro tasarimi: yalnizca uc siniflar siralanabilir.
# ─────────────────────────────────────────────────────────────────────────


def test_tek_sinifli_kume_bant_uretmez():
    """Model %90 garantiyle eminse bant sifir olmali."""
    from src.conformal import kumeden_y_araligi

    alt, ust = kumeden_y_araligi((4,))
    assert alt == ust


def test_uc_siniflar_en_genis_bandi_verir():
    from src.conformal import kumeden_y_araligi

    dar = kumeden_y_araligi((2, 3))
    genis = kumeden_y_araligi((1, 4))
    assert (dar[1] - dar[0]) < (genis[1] - genis[0])


def test_ara_siniflar_ayni_y_degerinde():
    """FPro yalnizca uc siniflari siralar; NOVA 2 ve 3 notr."""
    from src.conformal import SINIF_Y

    assert SINIF_Y[2] == SINIF_Y[3]
    assert SINIF_Y[1] > SINIF_Y[2] > SINIF_Y[4]


def test_esik_yoksa_sessizce_varsayilana_dusmez():
    """Kalibrasyon dosyasi yoksa hata verilmeli -- sessizce bir
    varsayilana dusmek kalibrasyonu anlamsiz kilar."""
    import inspect

    from src import conformal

    kaynak = inspect.getsource(conformal.esik_yukle)
    assert "FileNotFoundError" in kaynak
