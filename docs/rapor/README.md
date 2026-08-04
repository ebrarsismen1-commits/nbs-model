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

```
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 \
  python ~/.claude/skills/docx/scripts/office/validate.py \
  reports/NBS_Proje_Plani.docx
```

Windows'ta `PYTHONIOENCODING` şart — doğrulayıcı kendi çıktısındaki
ok karakterinde takılıyor.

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
