# docs/rapor/ — teknik rapor üretimi

`belge.js`, Word raporunu (`reports/NBS_Proje_Plani.docx`) üreten betiktir.

## Neden betik, neden elle yazılmış bir dosya değil

Rapordaki her sayı kod tarafından ölçülmüş bir değerdir. Elle yazılan bir
Word dosyası, kod değiştikçe sessizce eskir — ve hangi sayının güncel
olduğu belli olmaz.

Betik olunca rapor, kodun bir çıktısı hâline geliyor. Sayı değişirse
betik güncellenir ve rapor yeniden üretilir. Üretilen `.docx` dosyası
`.gitignore`'da; kaynak burada.

Bu, `reports/` klasörünün genel kuralının aynısı: **çıktı versiyonlanmaz,
onu üreten şey versiyonlanır.**

## Üretme

```
npm install -g docx        # bir kez
export NODE_PATH="$(npm root -g)"
node docs/rapor/belge.js reports/NBS_Proje_Plani.docx
```

## Doğrulama

Üretilen `.docx` dosyası açılmadan önce bozuk olmadığından emin olunmalı —
`belge.js` geçerli görünen ama Word'ün açamadığı bir dosya üretebilir.
Herhangi bir OOXML doğrulayıcı iş görür; en basiti dosyayı `python-docx`
ile açıp paragraf saymak:

```
python -c "import docx; d=docx.Document('reports/NBS_Proje_Plani.docx'); print(len(d.paragraphs), 'paragraf')"
```

Windows'ta doğrulayıcı çalıştırırken `PYTHONIOENCODING=utf-8` gerekebilir;
Türkçe karakterler ve ok işaretleri konsol kod sayfasında takılıyor.

## Sayılar nereden geliyor

Rapordaki değerler şu dosyalardan okunmalıdır (şu an elle yazılıyor,
ileride otomatikleştirilebilir):

| Bölüm | Kaynak |
|---|---|
| Model sonuçları | `reports/nova_metrikler.json` |
| Etiket denetimi | `reports/etiket_denetimi.json` |
| Conformal | `reports/conformal.json` |
| Etiket gürültüsü | `reports/etiket_gurultusu.json` |
| Duyarlılık | `reports/duyarlilik.json` |
| Veri kimliği | `MANIFEST.md` |

**Bilinen eksik:** sayılar şu anda betiğe elle yazılmış durumda. Yeni bir
ölçüm yapıldığında `belge.js` içindeki ilgili tabloyu güncellemeyi
unutmamak gerekiyor. Bunu JSON'lardan okuyacak şekilde otomatikleştirmek
sonraki iyileştirme.

## Biçim notları

- A4, 1 inç kenar boşluğu, Arial
- Kod blokları Consolas, tablolar çift genişlikli (`columnWidths` + hücre
  `width`) — aksi hâlde Google Docs'ta bozuluyor
- `ShadingType.CLEAR` kullanılıyor; `SOLID` siyah arka plan üretiyor
- Madde işaretleri `LevelFormat.BULLET` ile; elle unicode nokta konmuyor

---

## Bilgilendirme belgesi

`docs/bilgilendirme.js`, danışman bilgilendirmesi için daha kısa bir belge
üretir — durum, formüller, mimari akış, sonuç tabloları, sınırlılıklar ve
karar bekleyen konular. Figürler `reports/figures/` altından gömülür.

```
python -m src.figurler                 # once figurler
export NODE_PATH="$(npm root -g)"
node docs/bilgilendirme.js reports/NBS_Hoca_Bilgilendirme.docx
```

Sayılar `reports/*.json` dosyalarından okunur; belgede elle yazılmış sayı
yoktur. Sonuç değişirse belge yeniden üretilir.

## Kısa özet

`docs/ozet.js`, 5 sayfalık siyah-beyaz bir durum özeti üretir — içindekiler ve
figür yok, tek oturuşta okunur. Renk kullanılmaz; vurgu kalınlık, çerçeve ve
gri tonlarla yapılır.

```
export NODE_PATH="$(npm root -g)"
node docs/ozet.js reports/NBS_Ozet.docx
```
