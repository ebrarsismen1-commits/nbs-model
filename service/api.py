"""NBS skorlama servisi -- ILND uygulamasinin tuketecegi katman.

PLAN.md Faz 6 bunu ayri bir repo (nbs-api) olarak isaretliyor. Burada
duruyor cunku src/nbs.py ve src/mutfak.py'yi dogrudan kullaniyor; tasinirken
o iki dosya da yanina alinir.

IKI KATMAN, IKISI DE GEREKLI

  1. Arama    barkod -> skor.   data/processed/nbs_katalog.sqlite
              889.291 urun, 118 MB, sorgu 0,16 ms, MODEL YUKLENMEZ.
              Taramalarin cogu burada biter.

  2. Canli    besin degerleri -> skor.  Model + formul, ~7 ms.
              Dokumde olmayan urunler icin: kullanici etiketi fotograflar
              veya elle girer.

Ayrim onemli: model soguk yuklemesi 26 saniye suruyor. Aramanin ondan
bagimsiz olmasi, servisin ilk istekten itibaren cevap vermesini sagliyor.
Model ilk canli skorlama isteginde tembel yukleniyor.

CIPLAK SAYI DONMUYOR
Her cevapta `durum` var ve arayuz ona bakmak zorunda:

  tamam            tek skor gosterilir
  aralikli         bant gosterilir -- model emin degil
  mutfak_bileseni  AYRI OLCEK (MBS). NBS ile yan yana konmaz.
  eksik_veri       skor yok; kullanicidan besin degeri istenir

Kurulum:
    pip install fastapi uvicorn
    uvicorn service.api:app --reload
"""

from __future__ import annotations

import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.config import BIRINCIL
from src.mutfak import mbs_hesapla
from src.nbs import SINIRLANAN, TESVIK_MAKRO, nbs_hesapla

ROOT = Path(__file__).resolve().parent.parent
KATALOG = ROOT / "data" / "processed" / "nbs_katalog.sqlite"
MODEL_YOLU = ROOT / "data" / "processed" / "nova_lgbm.joblib"

_db: sqlite3.Connection | None = None
_model = None          # tembel yukleniyor -- bkz. modul aciklamasi
_ozellikler: list[str] = []


def _barkod_normalize(s: str) -> str:
    """UPC-A ve EAN-13 ayni anahtara insin. src/disa_aktar.py ile ayni kural."""
    return "".join(c for c in s if c.isdigit()).lstrip("0")


def _model_yukle():
    """Ilk canli skorlama isteginde cagriliyor. ~26 sn."""
    global _model, _ozellikler
    if _model is None:
        import joblib
        paket = joblib.load(MODEL_YOLU)
        _model, _ozellikler = paket["model"], paket["ozellikler"]
    return _model, _ozellikler


@asynccontextmanager
async def yasam(app: FastAPI):
    global _db
    if not KATALOG.exists():
        raise RuntimeError(f"{KATALOG} yok. Once: python -m src.disa_aktar")
    _db = sqlite3.connect(KATALOG, check_same_thread=False)
    _db.row_factory = sqlite3.Row
    yield
    _db.close()


app = FastAPI(title="NBS Skorlama Servisi", version="0.1.0", lifespan=yasam)


# ── Sozlesme ─────────────────────────────────────────────────────────

Durum = Literal["tamam", "aralikli", "mutfak_bileseni", "eksik_veri"]


class Skor(BaseModel):
    durum: Durum
    nbs: float | None = None
    alt: float | None = Field(None, description="bant alt siniri; durum=aralikli ise dolu")
    ust: float | None = None
    mbs: float | None = Field(None, description="AYRI OLCEK -- NBS ile karsilastirilmaz")
    alt_tip: str | None = None
    guven: float | None = None
    eksik: list[str] = []
    ad: str | None = None
    marka: str | None = None
    kaynak: Literal["katalog", "canli"] = "katalog"


class Besinler(BaseModel):
    """100 gram basina, gram cinsinden. Eksik olan None birakilir -- 0 DEGIL.

    Lifi 0 g olan urunle lif verisi olmayan urun ayni sey degildir.
    """
    proteins_100g: float | None = None
    fiber_100g: float | None = None
    saturated_fat_100g: float | None = None
    sugars_100g: float | None = None
    sodium_100g: float | None = None
    fat_100g: float | None = None
    carbohydrates_100g: float | None = None
    energy_kcal_100g: float | None = None


# ── Uc noktalar ──────────────────────────────────────────────────────


@app.get("/saglik")
def saglik() -> dict:
    n = _db.execute("SELECT count(*) FROM urun").fetchone()[0]
    return {"durum": "ayakta", "katalog_urun": n, "model_yuklu": _model is not None}


@app.get("/urun/{barkod}", response_model=Skor)
def urun(barkod: str) -> Skor:
    """Katalog aramasi. Model yuklenmez, ~0,16 ms."""
    b = _barkod_normalize(barkod)
    if not b:
        raise HTTPException(400, "barkod rakam icermiyor")
    r = _db.execute(
        "SELECT ad, marka, nbs, nbs_alt, nbs_ust, durum, guven FROM urun WHERE barkod=?",
        (b,),
    ).fetchone()
    if r is None:
        # Bulunamadi bir hata degil, akisin normal dali: uygulama kullanicidan
        # besin degeri isteyip /skorla'ya gonderir.
        raise HTTPException(404, "katalogda yok -- /skorla ile besin degeri gonderin")
    return Skor(
        durum=r["durum"], nbs=r["nbs"], alt=r["nbs_alt"], ust=r["nbs_ust"],
        guven=r["guven"], ad=r["ad"], marka=r["marka"], kaynak="katalog",
    )


@app.post("/skorla", response_model=Skor)
def skorla(besinler: Besinler) -> Skor:
    """Besin degerlerinden canli skorlama. Model ilk cagrida yukleniyor."""
    d = {
        "proteins_100g": besinler.proteins_100g,
        "fiber_100g": besinler.fiber_100g,
        "saturated-fat_100g": besinler.saturated_fat_100g,
        "sugars_100g": besinler.sugars_100g,
        "sodium_100g": besinler.sodium_100g,
    }
    eksik = [k for k in TESVIK_MAKRO + SINIRLANAN if d.get(k) is None]
    if eksik:
        return Skor(durum="eksik_veri", eksik=eksik, kaynak="canli")

    model, ozellikler = _model_yukle()
    import numpy as np

    ham = {
        **d,
        "fat_100g": besinler.fat_100g,
        "carbohydrates_100g": besinler.carbohydrates_100g,
        "energy-kcal_100g": besinler.energy_kcal_100g,
    }
    satir = np.array([[ham.get(o, np.nan) for o in ozellikler]], dtype=float)
    p = model.predict_proba(satir)[0]
    p1, p2, p3, p4 = (float(p[i]) for i in range(4))

    # Mutfak bileseni mi? Ayri olcek.
    if p2 >= 0.5:
        m = mbs_hesapla(besinler.fat_100g, besinler.saturated_fat_100g,
                        besinler.sugars_100g, besinler.sodium_100g)
        return Skor(durum="mutfak_bileseni", mbs=m.mbs, alt_tip=m.alt_tip,
                    guven=p2, kaynak="canli")

    s = nbs_hesapla(d, p1=p1, p4=p4, cfg=BIRINCIL, p2=p2, p3=p3)
    return Skor(
        durum=s.durum, nbs=s.nbs, alt=s.nbs_alt, ust=s.nbs_ust,
        guven=s.guven, eksik=list(s.eksik), kaynak="canli",
    )
