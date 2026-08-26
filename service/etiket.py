"""Besin degerleri tablosunu OCR metninden okur.

Kapsama sorununun cozumu burada. Katalog 889.291 urun tutuyor ama bu
dokumun %19,8'i; bes taramadan dordu iskaliyor. Cunku lif ve doymus yag
Open Food Facts'te cogu urunte bos.

Ama kullanici urunu elinde tutuyor ve o degerler paketin uzerinde YAZIYOR.
Bu modul OCR'in dokturdugu ham metni alip /skorla'nin bekledigi sozluge
ceviriyor. Motora yeni bir sey eklemiyor -- besin degeri uretiyor, gerisi
mevcut hat.

UC TUZAK

  1. 100 g mi porsiyon mu.  Turkiye etiketlerinde ikisi yan yana veriliyor.
     Formul 100 g istiyor; porsiyon sutunu okunursa skor SESSIZCE yanlis
     cikar. En tehlikeli hata bu -- sayi makul gorunur, dogrulanamaz.
     Cozum: sutun basligi aranir, bulunamazsa porsiyon sutunu reddedilir.

  2. Tuz mu sodyum mu.  AB mevzuati etikette TUZ yazilmasini istiyor,
     formul ise sodyum kullaniyor.  sodyum = tuz / 2,5
     Cevrilmezse sodyum 2,5 kat yuksek gorunur.

  3. Ondalik ayraci.  Turkce etikette virgul, OCR bazen nokta okuyor,
     bazen bosluk birakiyor ("1, 2"). Ucu de ayni sayi.

Ciktinin dogrulugu OCR'a bagli; bu modul yalnizca okunani dogru YORUMLAR.
Biyolojik gecerlilik src/dataset.py'deki filtreyle ayni: her besin 0-100 g
araliginda olmali.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# Etiket adi -> formul anahtari. Turkce ve Ingilizce birlikte; sira onemli,
# uzun desen once denenir ("doymus yag" > "yag").
ESLESME: list[tuple[str, str]] = [
    (r"yag asitleri[,\s]*toplam doymus|doymus yag|of which saturates?|saturated fat",
     "saturated-fat_100g"),
    (r"bunun sekerler|of which sugars?|toplam seker|sugars?", "sugars_100g"),
    (r"lif|diyet lifi|dietary fibre|fibre|fiber", "fiber_100g"),
    (r"protein", "proteins_100g"),
    (r"karbonhidrat|carbohydrate", "carbohydrates_100g"),
    (r"toplam yag|yag|total fat|fat", "fat_100g"),
    (r"sodyum|sodium", "sodium_100g"),
    (r"tuz|salt", "salt_100g"),
    (r"enerji|energy", "energy-kcal_100g"),
]

# 100 g sutununu isaret eden basliklar
YUZ_GRAM = re.compile(r"100\s*(g|gr|ml)\b", re.I)
# Porsiyon sutunu -- okunursa REDDEDILIYOR, bkz. modul aciklamasi
PORSIYON = re.compile(r"porsiyon|servis|per serving|porsiyonda|adet", re.I)

SAYI = re.compile(r"(\d+(?:[.,]\d+)?)")
SINIR = 100.0          # biyolojik gecerlilik, src/dataset.py ile ayni
TUZ_SODYUM = 2.5       # sodyum = tuz / 2,5


@dataclass
class EtiketSonuc:
    besinler: dict[str, float] = field(default_factory=dict)
    eksik: list[str] = field(default_factory=list)
    uyari: list[str] = field(default_factory=list)
    yuz_gram_dogrulandi: bool = False

    @property
    def skorlanabilir(self) -> bool:
        """X formulunun ihtiyac duydugu bes besin tam mi?"""
        return not self.eksik


def _sadelestir(s: str) -> str:
    """Turkce karakterleri duzlestirir, kucultur.

    OCR 'ş' yerine 's', 'ğ' yerine 'g' okuyabiliyor; desenleri sadelestirilmis
    metne uygulamak ikisini de yakaliyor.
    """
    s = s.replace("ı", "i").replace("İ", "i")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.lower()


def _sayi_oku(parca: str) -> float | None:
    """Satirdaki ilk sayiyi okur. Virgul ve bosluklu ondalik dahil.

    Yalnizca AYRACTAN sonraki bosluk kapatiliyor ("6, 8" -> "6,8"). Duz
    "6 8" birlestirilmiyor: o iki ayri sayi da olabilir ve 68 yapmak
    sessizce yanlis deger uretir.
    """
    temiz = re.sub(r"(\d[.,])\s+(\d)", r"\1\2", parca)
    m = SAYI.search(temiz)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", "."))
    except ValueError:
        return None


def ayristir(ham: str) -> EtiketSonuc:
    """OCR metnini besin sozluguna cevirir.

    Satir bazli calisiyor: her satirda once besin adi, sonra sayi araniyor.
    Tablo yapisi OCR'dan sonra genelde kayboluyor ama satir sirasi kaliyor.
    """
    sonuc = EtiketSonuc()
    satirlar = [s.strip() for s in ham.splitlines() if s.strip()]
    sade_tum = _sadelestir(ham)

    sonuc.yuz_gram_dogrulandi = bool(YUZ_GRAM.search(sade_tum))
    if not sonuc.yuz_gram_dogrulandi:
        sonuc.uyari.append(
            "100 g sutun basligi bulunamadi; degerler porsiyon basina olabilir")
    if PORSIYON.search(sade_tum) and not sonuc.yuz_gram_dogrulandi:
        sonuc.uyari.append(
            "porsiyon sutunu goruluyor ve 100 g dogrulanamadi -- deger kullanilmadi")
        sonuc.eksik = ["proteins_100g", "fiber_100g", "saturated-fat_100g",
                       "sugars_100g", "sodium_100g"]
        return sonuc

    ham_deger: dict[str, float] = {}
    for satir in satirlar:
        sade = _sadelestir(satir)
        for desen, anahtar in ESLESME:
            if anahtar in ham_deger:
                continue
            if re.search(desen, sade):
                d = _sayi_oku(sade)
                if d is not None:
                    ham_deger[anahtar] = d
                break                      # satir basina tek besin

    # Tuz -> sodyum. Etikette tuz yaziyor, formul sodyum istiyor.
    if "sodium_100g" not in ham_deger and "salt_100g" in ham_deger:
        ham_deger["sodium_100g"] = ham_deger["salt_100g"] / TUZ_SODYUM
        sonuc.uyari.append(
            f"sodyum tuzdan turetildi (tuz / {TUZ_SODYUM})".replace(".", ","))
    ham_deger.pop("salt_100g", None)

    # Biyolojik gecerlilik -- src/dataset.py ile ayni sinir
    for k, v in list(ham_deger.items()):
        if k == "energy-kcal_100g":
            if not 0 <= v <= 900:
                sonuc.uyari.append(f"{k} = {v} biyolojik olarak imkansiz, atildi")
                ham_deger.pop(k)
        elif not 0 <= v <= SINIR:
            sonuc.uyari.append(f"{k} = {v} biyolojik olarak imkansiz, atildi")
            ham_deger.pop(k)

    sonuc.besinler = ham_deger
    gerekli = ["proteins_100g", "fiber_100g", "saturated-fat_100g",
               "sugars_100g", "sodium_100g"]
    sonuc.eksik = [k for k in gerekli if k not in ham_deger]
    return sonuc
