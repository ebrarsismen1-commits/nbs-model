# Veri kaydı

Veri repoda durmaz. Burası verinin **nereden geldiğinin** kaydı — dosya
kaybolursa buradan birebir aynısı yeniden indirilir.

Yeni bir dump indirildiğinde bu dosya güncellenir ve **eski satır silinmez**;
altına yeni satır eklenir. Hangi sonucun hangi dump'tan çıktığı böyle izlenir.

---

## Open Food Facts — ürün dump'ı

| | |
|---|---|
| Dosya | `data/raw/products.csv.gz` |
| Kaynak | https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz |
| İndirme tarihi | 2026-08-01 |
| Dump tarihi (sunucu) | 2026-07-31 |
| Boyut | 1.275.171.186 bayt (1,19 GB) |
| SHA256 | `f72687ee8bc6522054fe69dbfda6b91902c16af1ec2e043cde27bc6c29ad8176` |
| Satır | 4.535.553 ürün (+ 1 başlık) |
| Kolon | 211 |
| Format | TAB ile ayrılmış, gzip. Adı `.csv` ama virgül değil sekme. |
| Lisans | ODbL |

### Bu dump'tan çıkan sayılar

| Küme | Adet |
|---|---|
| Toplam ürün | 4.535.553 |
| NOVA etiketi olan | 1.135.595 |
| 7 makro besin dolu | 893.656 |
| Makro + NOVA + biyolojik geçerli | 454.230 |
| Makro dolu, NOVA yok (model kazancı) | 435.141 |
| Makro + NOVA + 4 mikro | 238.631 |
| Baz çizgi (çoğunluk sınıfı NOVA 4) | %59,12 |

### Bilinen veri sorunları

- Negatif besin değerleri var (protein −4,76; demir −8,7)
- Tamsayı taşması sentinel'leri var (9,22337e+18 = 2^63)
- Bu yüzden biyolojik geçerlilik filtresi zorunlu, opsiyonel değil

---

## Doğrulama

```
python -c "import hashlib;h=hashlib.sha256();f=open('data/raw/products.csv.gz','rb');[h.update(b) for b in iter(lambda:f.read(1<<20),b'')];print(h.hexdigest())"
```

Çıktı yukarıdaki SHA256 ile aynı olmalı.
