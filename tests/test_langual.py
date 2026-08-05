"""Langual -> NOVA kuralinin davranisini kilitleyen testler.

En onemlisi test_bilinmiyor_islem_yok_sayilmaz. TURKOMP H0001'i "ISLEM
UYGULANMAMIS" diye ceviriyor ama Langual'da H0001 = TREATMENT APPLIED NOT
KNOWN. Cevirye guvenen bir kural sizma zeytinyagini NOVA 1 sayardi. Kanit
yoklugu, islem yoklugu degildir. Bir daha bu tuzaga dusulmesin.

Iki gercek TURKOMP kaydi referans olarak kullaniliyor (acur ve sizma
zeytinyagi). Kod listeleri kayitlarin kendi sayfalarindan alindi.
"""

from __future__ import annotations

import pytest

from src.langual import (
    A_YAG,
    F_ISIL_YOK,
    H_BILESEN_EKLENDI,
    H_BILESEN_IKAME,
    H_BILINMIYOR,
    H_ISLEM_YOK,
    J_FERMENTASYON,
    J_SOGUTMA,
    Z_SANAYI,
    fasetle,
    kapsam_raporu,
    nova_tahmin,
)

# Gercek TURKOMP kayitlari -- 08.01.0001 ve 05.02.0010
ACUR = [
    "A0152", "A0705", "A0731", "A0826", "A1010", "A1281", "B1404", "C0140",
    "E0150", "F0003", "G0003", "H0003", "J0001", "K0003", "M0001", "N0001",
    "P0026", "R0403",
]
ZEYTINYAGI_SIZMA = [
    "A0453", "A0700", "A0728", "A0806", "A1274", "B1299", "C0110", "E0130",
    "F0001", "G0001", "H0001", "J0001", "K0001", "M0172", "M0214", "N0001",
    "P0026", "R0403", "Z0112",
]


# ─────────────────────────────────────────────────────────────────────────
# Ceviri tuzagi
# ─────────────────────────────────────────────────────────────────────────


def test_bilinmiyor_islem_yok_sayilmaz():
    """H0001 'bilinmiyor' demek, 'islem yok' demek degil.

    TURKOMP cevirisi ikisini karistiriyor. Kural karistirmamali.
    """
    t = nova_tahmin(["H0001", "F0001", "J0001"])
    assert not t.kesin
    assert 1 in t.olasi and 4 in t.olasi
    assert H_BILINMIYOR in t.kanit


def test_islem_yok_bilinmiyordan_farkli_sonuc_verir():
    kanit_yok = nova_tahmin(["H0001", "F0003", "J0003"])
    islem_yok = nova_tahmin(["H0003", "F0003", "J0003"])
    assert islem_yok.olasi == frozenset({1})
    assert kanit_yok.olasi != islem_yok.olasi


# ─────────────────────────────────────────────────────────────────────────
# Gercek kayitlar
# ─────────────────────────────────────────────────────────────────────────


def test_acur_nova1():
    """Cig salatalik. Islem yok, isil islem yok."""
    t = nova_tahmin([*ACUR[:-6], "J0003"])
    assert t.olasi == frozenset({1})
    assert H_ISLEM_YOK in t.kanit and F_ISIL_YOK in t.kanit


def test_acur_gercek_haliyle_belirsiz():
    """TURKOMP acura J0001 (koruma bilinmiyor) vermis.

    Cig bir sebzeye J0003 (koruma yok) verilmesi beklenirdi. J faseti zayif
    doldurulmus. Kural bunu yutup NOVA 1 dememeli -- veri eksikligi gorunur
    kalmali.
    """
    t = nova_tahmin(ACUR)
    assert not t.kesin


def test_zeytinyagi_nova2_sanayi_kodu_yenmez():
    """Sizma zeytinyagi hem A0453 (yag) hem Z0112 (sanayi) tasiyor.

    Z0112'ye once bakan bir kural bunu NOVA 4 yapardi. Sanayide uretilmis
    olmak ultra-islenmis olmak degil; NOVA 2 zaten "dogadan cikarilan
    mutfak bileseni" demek.
    """
    t = nova_tahmin(ZEYTINYAGI_SIZMA)
    assert t.olasi == frozenset({2})
    assert A_YAG in t.kanit


def test_sanayi_kodu_tek_basina_nova4_yapmaz():
    t = nova_tahmin(["Z0112", "H0003", "F0003", "J0003"])
    assert 4 not in t.olasi or not t.kesin


# ─────────────────────────────────────────────────────────────────────────
# NOVA ayrimlari
# ─────────────────────────────────────────────────────────────────────────


def test_bilesen_ikamesi_nova4():
    t = nova_tahmin(["H0103", "F0022", "J0120"])
    assert t.olasi == frozenset({4})
    assert H_BILESEN_IKAME in t.kanit


def test_bilesen_eklendi_ayirt_edilemez():
    """H0225 neyin eklendigini soylemiyor. Tuz ise 3, renklendirici ise 4."""
    t = nova_tahmin(["H0225", "F0022"])
    assert t.olasi == frozenset({3, 4})
    assert H_BILESEN_EKLENDI in t.kanit


def test_fermentasyon_nova3():
    t = nova_tahmin(["H0003", "F0003", J_FERMENTASYON])
    assert t.olasi == frozenset({3})


def test_sogutma_nova1i_bozmaz():
    """NOVA sogutma ve dondurmayi 'az islenmis' sayiyor."""
    t = nova_tahmin(["H0003", "F0003", J_SOGUTMA])
    assert t.olasi == frozenset({1})


# ─────────────────────────────────────────────────────────────────────────
# Sozlesme
# ─────────────────────────────────────────────────────────────────────────


def test_bozuk_kod_sessizce_atilmaz():
    with pytest.raises(ValueError, match="bicimi bozuk"):
        nova_tahmin(["H0003", "h003", "F0003"])


def test_fasetle_gruplar():
    g = fasetle(ACUR)
    assert g["A"] == {"A0152", "A0705", "A0731", "A0826", "A1010", "A1281"}
    assert g["H"] == {"H0003"}


def test_kesin_olmayanda_nova_none():
    t = nova_tahmin(["H0225"])
    assert t.nova is None
    assert len(t.olasi) > 1


def test_bos_kod_listesi_karar_vermez():
    t = nova_tahmin([])
    assert t.olasi == frozenset({1, 2, 3, 4})


def test_kapsam_raporu_sayar():
    r = kapsam_raporu({
        "acur": ACUR,
        "zeytinyagi": ZEYTINYAGI_SIZMA,
        "fermente": ["H0003", "F0003", J_FERMENTASYON],
    })
    assert r["n"] == 3
    assert r["kesin"] == 2          # zeytinyagi + fermente
    assert r["kesinlik_orani"] == pytest.approx(2 / 3)
