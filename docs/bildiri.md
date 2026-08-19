# Bildiri — Eylül 2026

6 sayfalık bildiri için çalışma dosyası. Ne yazılacak, hangi sayı nereye,
neyi iddia edemeyiz. Yazarken buraya bakılır.

Oluşturma: 2026-08-19 · Teslim: Eylül'ün ilk yarısı

---

## 1. Durum

Malzeme hazır, eksik olan sunum. Kod tarafında bildiri için yapılacak bir iş
yok; tüm sayılar ölçülmüş, figürler üretiliyor, testler yeşil.

| | |
|---|---|
| Süre | ~3 hafta |
| Kod durumu | Faz 4 kod tarafı kapalı, 84 test geçiyor |
| Figürler | 4 adet, `src/figurler.py` üretiyor |
| Bekleyen | Diyetisyen denetimi (bildiriye yetişmez, sorun değil) |

---

## 2. Çerçeve: neyi anlatıyoruz

**Seçilen: belirsizlik bildiren beslenme skoru.**

Çekirdek iddia: Nutri-Score, NOVA, FPro — hepsi tek sayı verip belirsizliği
hiç konuşmuyor. Biz konformal tahminle kalibre kapsama garantisi ekliyoruz ve
ürünlerin **%18,8'inin** gerçekten tek sayı değil aralık hak ettiğini
gösteriyoruz.

Neden bu: projenin en savunulabilir ve en kolay anlatılan iddiası, ve
sonuçları eksiksiz. 6 sayfaya sığar.

**Değerlendirilip bırakılanlar:**

| Aday | Neden bırakıldı |
|---|---|
| Dairesellik / sızıntı metodolojisi | Öğretici ama kendi önceki işi eleştirmek; 6 sayfada ince kalır. Giriş bölümünde motivasyon olarak kullanılacak |
| Mutfak bileşenleri ayrı ölçek (MBS) | Özgün ama dar; yer kalırsa ikincil katkı olarak girer |

---

## 3. Altı sayfalık iskelet

| Bölüm | Sayfa | İçerik |
|---|---|---|
| 1. Giriş | 0,75 | Beslenme skorları tek sayı veriyor, hata payı yok. Problem bu. |
| 2. İlgili çalışmalar | 0,75 | Nutri-Score, NOVA, NRF9.3, FPro, PAHO — ve boşluk |
| 3. Yöntem | 1,75 | Veri · mimari · konformal |
| 4. Bulgular | 1,5 | Sınıflandırıcı · kapsama · bant · USDA |
| 5. Tartışma ve sınırlılıklar | 0,75 | Marjinal vs koşullu, NOVA 3/4 |
| 6. Sonuç + kaynakça | 0,5 | |

### Bölüm 3'ün omurgası

Sıra önemli — her adım bir öncekinin sorusunu cevaplasın:

1. **Veri.** OFF dökümü, modellenebilir küme, marka bazlı bölme.
2. **Neden formül ve model ayrı.** Hedef değişken modele girdi olarak
   verilirse model formülü ezberler. Ayrım bunun yapısal çözümü. *(Şekil 1)*
3. **X ekseni.** NRF9.3 yapısı, TÜBER referansları, kırpma kuralı, ölçekleme.
4. **Y ekseni.** LightGBM → NOVA olasılıkları → FPro formülü.
5. **Konformal.** LAC, kalibrasyon kümesi, eşik, tahmin kümesi → bant.

---

## 4. Hangi sayı nereye

Kaynak tek: `reports/*.json`. Metne elle sayı yazılmaz, buradan alınır.

### Veri (Bölüm 3)

```
OFF dökümü              4.535.553 ürün      MANIFEST.md
modellenebilir küme       454.172 ürün
skorlanan toplam          889.291 ürün
bölme                   MARKA BAZLI — aynı markanın ürünleri
                        eğitim ve teste dağılmıyor
```

### Sınıflandırıcı (Bölüm 4) — `nova_metrikler.json`

```
LightGBM              %83,78 doğruluk · makro F1 0,849
çoğunluk sınıfı       %59,99            · makro F1 0,187
lojistik regresyon    %70,66            · makro F1 0,624

sınıf bazlı duyarlılık
  NOVA 1  %92,1     NOVA 2  %93,8
  NOVA 3  %74,5     NOVA 4  %84,7

model: 27 özellik (19 ham besin + 8 türetilmiş oran)
       n_estimators 1500 · num_leaves 63 · lr 0,05 · erken durdurma 100
```

**Baz çizgi mutlaka raporlansın.** %59,99 olmadan %83,78 yorumlanamaz.

### Konformal (Bölüm 4) — `conformal.json`

```
yöntem                LAC (Sadinle, Lei & Wasserman 2019)
α = 0,10 → eşik       0,6685
kalibrasyon n         42.224
değerlendirme n       45.778

kapsama               %90,55        (hedef %90)
ortalama küme boyutu  1,18
tek sınıflı           %82,29

koşullu kapsama
  NOVA 1  %93,26     NOVA 2  %94,54
  NOVA 3  %84,44 ←   NOVA 4  %91,96
```

### Skorlama çıktısı (Bölüm 4)

```
tek skor            678.584   %76,3
aralık (bant)       167.252   %18,8
mutfak bileşeni      43.455    %4,9
```

### Destekleyici bulgular (Bölüm 4, kısa)

```
USDA çapraz doğrulama    4.177 eşleşen ürün, medyan fark ~0
                         → sistematik sapma yok
etiket denetimi          tanımsal çelişki %0,90
                         model-etiket ayrışması %10,64
duyarlılık               ρ > 0,98 — skor referans seçimine dayanıklı
ağırlık w                X–Y korelasyonu 0,434 · w* = 0,52 · ρ = 0,9995
```

---

## 5. Figürler

`src/figurler.py` üretir. `reports/figures/` `.gitignore`'da — çıktı
versiyonlanmaz, üreten kod versiyonlanır. PDF LaTeX'e, PNG göz kontrolüne.

| Figür | Bölüm | Ne anlatıyor |
|---|---|---|
| `fig1_mimari` | 3 | X kapalı formül / Y model ayrımı — model NBS'yi görmüyor |
| `fig2_konformal` | 4 | (a) garanti tutuyor mu (b) bedeli ne |
| `fig3_sinif_kapsama` | 4 veya 5 | Marjinal garanti koşullu garanti değil |
| `fig4_karisiklik` | 4 | Model nerede yanılıyor — 3 ile 4 karışıyor |

Şablon çift sütunlu değilse `TAM_GENISLIK` sabitini değiştirmek yeterli.

**Yer darsa:** `fig4` çıkarılabilir, karışıklık bilgisi metinde iki cümleyle
verilir. `fig3` çıkarılmasın — bildirinin dürüstlük noktası orada.

---

## 6. Sınıf 3'ü öne çıkar, gizleme

Koşullu kapsama NOVA 3'te %84,44'e düşüyor. Bu bir kusur gibi görünüyor ama
**bilerek raporlanması bildiriyi güçlendirir.**

Konformal tahminin garantisi **marjinaldir** — tüm ürünler üzerinden ortalama
olarak sağlanır, sınıf bazında sapabilir. Bunu bilip ölçen ve raporlayan bir
çalışma, yöntemi anladığını gösterir. Gizleyip sonra hakemin bulması en kötü
senaryo.

Yazılacak cümlenin özü: *"Garanti marjinaldir; koşullu kapsama sınıf 3'te
%84,44'e düşmektedir ve bunun nedeni NOVA 3/4 sınırının besin profilinden
değil katkı maddesi listesinden ayrılmasıdır."*

İki bağımsız ölçüm aynı yeri işaret ediyor — karışıklık matrisi de konformal
küme boyutu da NOVA 3'ü gösteriyor. Bu tutarlılık da yazılsın.

---

## 7. Kırmızı çizgiler

Bunlar **bildiriye giremez.** Kaynak: `PLAN.md` §6.

| İfade | Gerçek |
|---|---|
| ❌ "1,26 milyon üründe doğrulandı" | 1,26M temizlenmiş veri boyutuydu; eğitim kümesi 454.172 |
| ❌ "NOVA etiketlerinde %58 tutarsızlık" | Tanımsal çelişki %0,90; model-etiket ayrışması %10,64 |
| ❌ "50'den fazla türetilmiş özellik" | Bugünkü hatta 8 türetilmiş oran (27 özellik toplam) |
| ❌ TÜRKOMP / "Türk mutfağına özgü gıdalar" | Yapılmadı. Lisans engeli var, veri alınmadı |
| ❌ Diyetisyen doğrulaması | Dönmedi |
| ❌ "sustainability impact derived from NOVA" | İngilizcede çevresel ayak izi demek; kastedilen o değil |
| ⚠️ Arora atfı | Yazar adları hatalı — doğrusu **Arora, N. … Bagler, G.** |
| ✅ Baz çizgi | %59,99 **mutlaka** raporlansın |

**Kültürel uyarlama nasıl anlatılır:** TÜRKOMP yok, ama TÜBER referansları
var ve gerçek. "Referans değerler Türkiye Beslenme Rehberi'nden alınmıştır"
denebilir. "Türk mutfağına özgü gıdalar dahil edilmiştir" **denemez.**

---

## 8. Kaynakça çekirdeği

Bildiride mutlaka olması gerekenler:

- **NRF9.3** — Fulgoni, Keast & Drewnowski (2009), *J Nutr* 139(8):1549–54
- **FPro** — Menichetti, Ravandi, Mozaffarian & Barabási (2023),
  *Nat Commun* 14:2312 — Y ekseni buradan
- **Konformal (LAC)** — Sadinle, Lei & Wasserman (2019)
- **Confident learning** — Northcutt ve ark. (2021)
- **PAHO** (2016) — mutfak bileşenlerinin ayrı ele alınması
- **NOVA** — Monteiro ve ark.
- **TÜBER** — T.C. Sağlık Bakanlığı (2022)
- **Nutri-Score** — Sarda, Julia ve ark. (2024)
- **REFORMS** — Kapoor ve ark., 32 maddelik kontrol listesi
- **Drewnowski & Fulgoni (2021)** — besin profilleme modeli geliştirme kılavuzu

Tam künyeler `docs/decisions.md` kaynakça bölümünde.

REFORMS'a hizalanmak, "sızıntı duyarlı protokolümüz" iddiasını kendi icadı
olmaktan çıkarıp yerleşik bir standarda bağlar. Yer varsa bir cümleyle
belirtilsin.

---

## 9. Takvim

**1. hafta (19–25 Ağustos)**
- [ ] Konferans şablonunu indir; sayfa/format/dil kısıtlarını gör
- [ ] Figür boyutlarını şablona göre ayarla (`TAM_GENISLIK`)
- [ ] Bölüm 3 ve 4'ü yaz — sayılar hazır, en kolay kısım

**2. hafta (26 Ağustos – 1 Eylül)**
- [ ] Giriş ve ilgili çalışmalar
- [ ] Tartışma ve sınırlılıklar
- [ ] Kaynakça düzeni

**3. hafta (2–8 Eylül)**
- [ ] Revizyon, sayfa sayısına sığdırma
- [ ] Sayıları `reports/*.json` ile son kez karşılaştır
- [ ] Kırmızı çizgi kontrolü (§7)
- [ ] Gönderim

Malzemenin çoğu `docs/rapor/belge.js` içinde zaten var; oradan taşınabilir.

---

## 10. Açık işler

1. **Yenilik kontrolü — yapılmadı.** *"Hiçbir beslenme skorlama sisteminde
   belirsizlik/hata payı yok"* iddiası bildirinin bel kemiği. Literatürde
   doğrulanmadan yazılmamalı; yanlışsa çerçeve değişir. **Bu, yazmaya
   başlamadan önce kapatılması gereken tek şey.**

2. **Konferans belli değil.** Şablon, dil (Türkçe/İngilizce), sayfa formatı
   ve kesin tarih buna bağlı.

3. **Yazar sırası ve kurum bilgileri** — belirlenmedi.

4. **Yapay zekâ desteği beyanı.** Çoğu dergi ve TÜBİTAK, YZ desteğinin
   makalede beyan edilmesini istiyor. Konferansın kuralına bakılsın.
