# NBS — Beslenme Denge Skoru

Gıdanın besin yoğunluğunu ve işlenme düzeyini tek bir sürekli skorda (0–100)
birleştiren model.

Planın tamamı: [PLAN.md](PLAN.md)

---

## Klasörler

| Klasör | Ne yaşar | Git'e girer mi |
|---|---|---|
| `data/raw/` | İndirilen ham dump. Dokunulmaz. | hayır |
| `data/interim/` | Ara ürünler. Silinebilir, script üretir. | hayır |
| `data/processed/` | Dondurulmuş eğitim kümeleri. | hayır |
| `src/` | Kalıcı kod. Sonuç üreten her şey burada. | evet |
| `tests/` | Kapılar. Sızıntı testi burada. | evet |
| `notebooks/` | Keşif. Buradan yayına sayı çıkmaz. | evet |
| `reports/` | Üretilen figür ve tablolar. | hayır |
| `docs/` | Karar günlüğü, kolon envanteri. | evet |

`data/` ve `reports/` git'in görmediği bölge. Veri repoda durmaz; nereden
geldiği `MANIFEST.md`'de kayıtlı, oradan yeniden indirilir.

---

## Kurulum

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

## Çalıştırma

```
.venv/Scripts/python.exe src/prepare.py    # dump -> parquet
.venv/Scripts/python.exe src/profile.py    # veri profili
.venv/Scripts/python.exe -m pytest         # kapilar
```

---

## Bu projede yapılmayanlar

- **Dış yapay zekâ servisi kullanılmaz.** LLM API'si yok, hazır model servisi
  yok. Model burada eğitilir. Gerekçe: "bir LLM'e sorduk" savunulabilir bir
  bilimsel yöntem değil.
- **Notebook'tan yayına sayı çıkmaz.** Bkz. `notebooks/README.md`.
- **Ham veri düzenlenmez.** Temizlik `interim/`de olur; `raw/` olduğu gibi kalır.
- **Elle düzenlenmiş figür olmaz.** Figür değişecekse script değişir.

---

## Veri kaynağı

Open Food Facts, ODbL lisanslı. Türetilmiş veri **dağıtılırsa** aynı lisans
yükümlülüğü doğar; kendine saklarsan doğmaz. Ticarileştirme kararı verildiğinde
bu yeniden değerlendirilmeli.
