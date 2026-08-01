"""SIZINTI KAPISI.

Bu testler bir uslup tercihi degil; ikisi de yasanmis bir hatadan geliyor.

OLAY 1 -- R2 = 0.999
    Onceki kurulumda hedef (NBS) besin oranlarindan hesaplaniyor, sonra
    model AYNI oranlardan o hedefi tahmin ediyordu. Model formulu ezberledi.
    Duzeltme "oran ozelliklerine gecmek" sanildi ama oranlar formulun
    kendisiydi -- sizinti giderilmedi, yer degistirdi.

OLAY 2 -- hedefin tanimini sizdirmak
    Hedef artik NOVA. NOVA 4'un TANIMI katki maddesi iceriyor.
    `additives_n` modele verilirse model besin profilini degil,
    etiketleme kuralini ogrenir.

Yeni bir ozellik eklendiginde bu testler kirilirsa: ozellik kayit
defterine (src/features.py) rolu ile birlikte eklenmemis demektir.
"""

from __future__ import annotations

import inspect

import pandas as pd
import pytest

from src import features as F
from src import nbs as N
from src.config import BIRINCIL


# ─────────────────────────────────────────────────────────────────────────
# Kayit defteri butunlugu
# ─────────────────────────────────────────────────────────────────────────


def test_sizintili_kolon_model_girdisi_olamaz():
    yasak = set(F.rolce(F.Rol.SIZINTI))
    girdi = set(F.MODEL_GIRDILERI)
    ihlal = yasak & girdi
    assert not ihlal, f"Sizintili kolon model girdisinde: {ihlal}"


def test_hedef_model_girdisi_olamaz():
    hedef = set(F.rolce(F.Rol.HEDEF))
    assert not (hedef & set(F.MODEL_GIRDILERI)), "Hedef kendi girdisi olamaz"


def test_kiyas_skorlari_girdi_degil():
    """Nutri-Score girdi degil, sinav. Girdi olursa yakinsak gecerlilik
    testi anlamsizlasir -- kendi kendini dogrulamis oluruz."""
    kiyas = set(F.rolce(F.Rol.KIYAS))
    assert not (kiyas & set(F.MODEL_GIRDILERI))


def test_additives_n_yasakli():
    """NOVA 4 tanimi katki maddesi iceriyor -- ozellik olarak kullanilamaz."""
    assert F.KAYIT_INDEX["additives_n"].rol is F.Rol.SIZINTI


def test_ingredients_text_yasakli():
    """NOVA elle icerik listesine bakilarak atanir; etiketi ureten bilgi."""
    assert F.KAYIT_INDEX["ingredients_text"].rol is F.Rol.SIZINTI


def test_her_kayit_benzersiz():
    adlar = [o.ad for o in F.KAYIT]
    assert len(adlar) == len(set(adlar)), "Kayit defterinde tekrar eden ad var"


# ─────────────────────────────────────────────────────────────────────────
# model_matrisi tek kapi olmali
# ─────────────────────────────────────────────────────────────────────────


def test_model_matrisi_yalnizca_kayitli_girdi_gecirir():
    df = pd.DataFrame(
        {
            "proteins_100g": [10.0],
            "fiber_100g": [3.0],
            "additives_n": [5],            # sizinti
            "nova_group": [4],             # hedef
            "nutriscore_score": [12],      # kiyas
            "product_name": ["x"],         # kimlik
        }
    )
    X = F.model_matrisi(df)
    for yasak in ("additives_n", "nova_group", "nutriscore_score", "product_name"):
        assert yasak not in X.columns, f"{yasak} model matrisine sizdi"
    assert "proteins_100g" in X.columns


def test_kayitsiz_kolon_gecmez():
    df = pd.DataFrame({"proteins_100g": [10.0], "uydurma_kolon": [1.0]})
    X = F.model_matrisi(df)
    assert "uydurma_kolon" not in X.columns


# ─────────────────────────────────────────────────────────────────────────
# Yapisal kural: NBS tahmin edilmez
# ─────────────────────────────────────────────────────────────────────────


def test_nbs_hedef_olarak_tanimli_degil():
    """NBS bir formul; tahmin hedefi olamaz.

    Hedef listesinde NBS'ye benzer bir sey belirirse, Olay 1 geri gelmis
    demektir.
    """
    hedefler = F.rolce(F.Rol.HEDEF)
    for h in hedefler:
        assert "nbs" not in h.lower()
        assert "balance_score" not in h.lower()


def test_nbs_modulunde_egitim_yok():
    """nbs.py hesap yapar, ogrenmez. Model kutuphanesi import etmemeli."""
    kaynak = inspect.getsource(N)
    for yasak in ("lightgbm", "sklearn", "LGBM", "fit("):
        assert yasak not in kaynak, (
            f"nbs.py icinde '{yasak}' var -- formul ogrenilmeye baslanmis"
        )


# ─────────────────────────────────────────────────────────────────────────
# Basari cok yuksekse alarm
# ─────────────────────────────────────────────────────────────────────────

BAZ_CIZGI = 0.5912  # cogunluk sinifi NOVA 4, olculmus (MANIFEST.md)


def sinifllandirma_dogrulugu_makul(dogruluk: float) -> None:
    """Egitim sonrasi cagrilir. Sinirlar disina cikan sonuc alarm uretir.

    Ust sinir: OFF etiketleri topluluk katkisi ve gurultulu. %95 uzeri
    dogruluk, etiket gurultusunden daha iyi bir sonuc demektir ki bu
    mumkun degil -- sizinti aranmali.
    """
    assert dogruluk > BAZ_CIZGI, (
        f"Dogruluk {dogruluk:.4f}, baz cizgi {BAZ_CIZGI:.4f}. "
        "Model cogunluk sinifini tahmin etmekten kotu."
    )
    assert dogruluk < 0.95, (
        f"Dogruluk {dogruluk:.4f} -- gurultulu etiketlerde bu deger "
        "gercekci degil. Sizinti aranmali."
    )


def test_alarm_esikleri_calisiyor():
    sinifllandirma_dogrulugu_makul(0.673)          # bildirideki deger, gecmeli
    with pytest.raises(AssertionError):
        sinifllandirma_dogrulugu_makul(0.999)      # Olay 1
    with pytest.raises(AssertionError):
        sinifllandirma_dogrulugu_makul(0.55)       # baz cizginin altinda
