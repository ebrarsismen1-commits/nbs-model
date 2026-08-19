# Karar günlüğü — NBS formülü

Her karar bir kaynağa dayanır. Kaynağı olmayan karar, karar değil tercihtir ve
hakem masasında savunulamaz.

Çerçeve: **Drewnowski & Fulgoni (2021), "How to Develop Nutrient Profiling
Models Intended for Global Use: A Manual", Advances in Nutrition.**
On adımlık prosedür. Aşağıdaki başlıklar o adımlar.
https://pmc.ncbi.nlm.nih.gov/articles/PMC8166553/

Durum: ✅ karar verildi · 🟡 öneri var, onay bekliyor · ❌ açık

---

## 1. Besin bileşim verisi ✅

Open Food Facts, 2026-07-31 dump'ı. 4.535.553 ürün, markalı paketli gıda.
Detay: `MANIFEST.md`.

Markalı ürün dahil — çünkü hedef kullanım paketli gıda taraması.

## 2. Model kapsamı: genel mi kategori-özel mi 🟡

**Sorun ölçüldü.** NRF9.3'ü ham hâliyle uyguladığımızda NOVA grupları boyunca
monotonik çıkmıyor:

```
NOVA 1   NRF ortanca =  38,3
NOVA 2   NRF ortanca = −74,4   ← en düşük
NOVA 3   NRF ortanca =   1,2
NOVA 4   NRF ortanca = −14,7
```

NOVA 2 (yağ, tuz, şeker gibi mutfak bileşenleri) en kötü puanı alıyor, çünkü
saf yağın içinde protein/lif/vitamin yok, yalnız "sınırlanan" besinler var.
Oysa zeytinyağı 100 gram olarak tüketilmiyor.

**Literatürün cevabı: bu bileşenler ayrı ele alınır.**
PAHO Nutrient Profile Model yalnızca işlenmiş ve ultra-işlenmiş gıdaları
değerlendiriyor; mutfak bileşenlerini (yağ, tereyağı, bal, tuz, şeker)
kapsam dışı bırakıyor — gerekçe: bunlar yemek değil, yemeğin içine giren
bileşen.
https://iris.paho.org/bitstream/handle/10665.2/18621/9789275118733_eng.pdf

**KARAR: Mutfak bileşenleri ayrı bir ölçekte skorlanacak.** (2026-08-01)

Kapsam dışı bırakmak (PAHO) yerine kendi içinde karşılaştırma: zeytinyağı
palm yağıyla, tereyağı margarinle kıyaslanır. Ana ölçeğe karışmaz.

Gerekçe: kapsam dışı bırakmak bilimsel olarak en temiz yol ama kullanıcı
markette zeytinyağı tarayınca "skor yok" görür. Ayrı ölçek hem NOVA 2'nin
100 g sorununu çözer hem kullanıcıyı boşta bırakmaz. Literatürde mutfak
bileşenleri için ML tabanlı kategori-içi skorlama yok — bu özgün bir katkı
alanı.

Maliyeti: ikinci bir formül, ayrı doğrulama, ve aşağıdaki yeni soru.

**YENİ AÇIK SORU — yönlendirme kuralı.** Bir ürünün mutfak bileşeni olduğunu
nasıl anlayacağız? Etiket varsa `nova_group = 2` yeter. Ama 435.141 üründe
etiket yok; orada sınıflandırıcının `p₂`'sine bakmak gerekir.

Seçenekler:
- `p₂ > eşik` → mutfak ölçeğine yönlendir
- `categories_en` içinde yağ/şeker/tuz geçiyorsa yönlendir
- İkisi birden (model + kategori teyidi)

Karar verilmedi. `p₂`'nin tek başına güvenilir olup olmadığı ölçülmeli —
NOVA 2 eğitim kümesinde yalnızca 13.955 kayıt (%3,07), yani model bu sınıfta
az örnek görüyor. Bildiride NOVA 2 recall'u %95,05 çıkmıştı, bu umut verici
ama küçük ve ayrık bir sınıfta beklenen bir sonuç.

## 3. Sınırlanan besinler ✅

Doymuş yağ, şeker, sodyum. Enerji ayrı tartışılacak (bkz. adım 7).
Manual: yüksek gelirli ülkelerde enerji cezası uygundur; obezite odaklı.

## 4. Teşvik edilen besinler 🟡

NRF9.3'ün dokuzu: protein, lif, A vit, C vit, E vit, kalsiyum, demir,
magnezyum, potasyum.

Manual'in bulgusu: **optimum 9–12 besin.** Dokuzdan az yetersiz, on ikiden
fazlası performansı düşürüyor. Yani NRF9.3'teki "9" keyfî değil, ampirik.

Veride doluluk ölçüldü (modellenebilir kümede): demir %59,6 · kalsiyum %59,3 ·
C vit %55,9 · potasyum %56,6 · A vit %54,0 · magnezyum %53,7 · çinko %53,5 ·
D vit %52,3 · B12 %49,1.

**Açık:** E vitamini parquet'e alınmadı, `prepare.py`'a eklenecek.

## 5. Protein kalitesi ❌

Hayvansal/bitkisel ayrımı yapılacak mı? OFF'ta bu bilgi doğrudan yok,
`categories_en`'den çıkarılması gerekir. Muhtemelen bu fazın dışında.

## 6. Referans değerler: nereden? 🟡

**Öneri: TÜBER 2022** (Türkiye Beslenme Rehberi, Sağlık Bakanlığı).
https://hsgm.saglik.gov.tr/media/attachments/2025/05/12/turkiye-beslenme-rehberi-2022.pdf

Gerekçe: NRF orijinali ABD günlük değerlerini kullanıyor. TÜBER'e geçmek
"kültürel uyarlama" iddiasına gerçek metodolojik içerik kazandırır — yalnızca
"Türk gıdası ekledik" değil, "Türk referans alımlarına göre skorladık" olur.
Manual de yerel standart kullanımını açıkça destekliyor (adım 6: "local or
WHO/FAO reference values").

**Yapılacak:** TÜBER PDF'inden protein, lif, vitamin ve mineral referans
değerleri çıkarılacak; hangi yaş/cinsiyet grubunun alınacağına karar verilecek
(yetişkin ortalaması mı, en yüksek ihtiyaç mı).

## 7. Hesap tabanı: 100 g mı, 100 kcal mi? 🟡

Manual bu adımı kritik sayıyor ve bizim sorunumuzu birebir tarif ediyor:

> 100 g temeli, az miktarda tüketilen enerji yoğun gıdaları (kuruyemiş,
> peynir, yağ) haksız yere cezalandırır.

**Öneri: hibrit.** Fransız SAIN,LIM modelinin yaklaşımı — teşvik edilen
besinler **100 kcal** başına, sınırlanan besinler **100 g** başına.

Bu, zeytinyağı/kuruyemiş sorununu adım 2'deki kategori ayrımından bağımsız
olarak da yumuşatır. İki çözüm birbirini dışlamıyor.

**Karar bekliyor.** Hibrit mi, saf 100 g mı?

## 8. Telafi (compensation) ❌

İyi besinler kötüleri ne kadar telafi edebilsin?

- NRF: tam telafi — yüksek protein, yüksek sodyumu dengeleyebilir
- Nutri-Score: sınırlı telafi — negatif puan yüksekse protein sayılmaz

Protein bar örneği tam bu sorun: NRF 70,4 alıyor ama NOVA 4.
Tam telafiye izin verirsek ultra-işlenmiş ürünler yüksek skor alabilir.

**Açık. Bu, formülün en normatif kararı.**

## 9. Algoritma: NBS'nin biçimi 🟡

```
NBS = w · X + (1 − w) · Y          ikisi de 0–100
```

### Y ✅ — FPro'dan alınıyor, kendi icadımız değil

Menichetti ve ark. (2023) FPro skorunu şöyle tanımlıyor:

```
FPro_k = ( 1 − p₁ᵏ + p₄ᵏ ) / 2         0 = ham, 1 = ultra işlenmiş
```

Bizim kullanımımız (yüksek = iyi olacak şekilde ters çevrilmiş):

```
Y = 100 × ( 1 + p₁ − p₄ ) / 2
```

**Kritik tasarım kararı: yalnızca p₁ ve p₄ kullanılıyor.** NOVA 2 ve 3
olasılıkları skora hiç girmiyor. Makalenin gerekçesi: bu ikisi "artan işlenme
derecesine göre net biçimde sıralanabilen iki uç sınıf"; ara sınıflar değil.

Bu, adım 2'de ölçtüğümüz NOVA 2 anomalisinin (NRF ortanca −74,4) bağımsız
teyidi. Ara sınıfların sıralaması güvenilir değil, bu yüzden skora sokulmuyor.

**Sonuç: `c_k` ceza vektörü kararı ortadan kalktı.** Keyfî parametre yok.

Not: `p₁` ve `p₄`'e ek olarak `p₂` ve `p₃`'ün toplamı belirsizlik göstergesi
olarak kullanılabilir — model hangi uca yakın olduğuna karar veremiyorsa
skor verilmemeli (bkz. güven eşiği).

**Lisans uyarısı:** FoodProX kodu AGPL-3.0 ve "yalnızca araştırma ve eğitim
amaçlı". Formül matematiksel ifadedir, atıfla kullanılabilir; **kod
kopyalanmaz** — AGPL bulaşıcı olduğu için ticari plan bundan zarar görür.
Y'yi kendi kodumuzla yazacağız.

### Güven eşiği ✅ — 0,65 (2026-08-01)

Model emin değilse skor üretilmez; `durum = "belirsiz"` döner.

**Eşik ölçülerek seçildi.** Test bölmesinde (n=45.778):

```
yanlış tahminlerin güven ortancası : 0,652
doğru  tahminlerin güven ortancası : 0,899

eşik   kapsam   doğruluk
0,00   100,0%     83,8%
0,60    86,5%     88,4%
0,65    80,6%     89,8%   ← seçilen
0,70    74,3%     91,4%
0,80    60,4%     94,1%
```

Eşik, **yanlış tahminlerin güven ortancasına** konuldu. Böylece hataların
yarısından fazlası eleniyor. 0,70 ve üstü kapsamın dörtte birini
kaybettiriyor; 0,60 hataların yarısını geçiriyor. 0,65 ikisi arasındaki denge.

Güven, modelin **tüm sınıflar arasındaki en yüksek olasılığıdır** — yalnızca
p₁ ve p₄'e bakılsaydı, NOVA 3'ten emin olan bir ürün yanlışlıkla elenirdi.

Sabit `src/config.py` içinde `GUVEN_ESIGI`, davranış
`tests/test_nbs.py` içinde kilitli.

### Açık kalanlar

- `w` — besin mi işlenme mi ağır bassın? Başlangıç önerisi 0,5.

### FoodProX'ten alınacak diğer teknik kararlar

| Konu | Onların çözümü | Bizde durum |
|---|---|---|
| Girdi paneli | 12 besin (FDA etiketi alt kümesi, kalori ve trans yağ hariç) | markalı ürün için uygun, OFF'a uyuyor |
| Topluluk | 5 rastgele orman, olasılık ortalaması | LightGBM ile tekrar değerlendirilecek |
| Sınıf dengesizliği | SMOTE | bizde NOVA 4 %59,1 · NOVA 2 %3,07 |

## 10. Doğrulama ✅ (yöntem seçildi, henüz koşulmadı)

Manual'in önerdiği beş test:

| Test | Nasıl | Durum |
|---|---|---|
| Yapı geçerliliği | NOVA grupları boyunca monotonik düşüş | bildiride var (79,1→24,0) |
| Çapraz model | Nutri-Score ile korelasyon (orta olmalı) | `nutriscore_score` %99,6 dolu |
| **Enerji yoğunluğu tuzağı** | Yüksek skorlu ürünler sadece düşük kalorili mi? | koşulmadı |
| **Fiyat tuzağı** | Yüksek skor sadece pahalı ürünlere mi gidiyor? | OFF'ta fiyat yok |
| Uzman görüşü | Diyetisyen sıralamasıyla uyum | planlandı |

Üçüncüsü önemli ve kolay atlanır: manual açıkça uyarıyor — yüksek puan alan
gıdalar sadece "az kalorili" gıdalar çıkıyorsa model bir şey ölçmüyor demektir.

---

## Karar özeti — 2026-08-01

| # | Konu | Karar |
|---|---|---|
| 2 | NOVA 2 (mutfak bileşenleri) | **Ayrı ölçekte skorlanacak** |
| 3 | Sınırlanan besinler | Doymuş yağ, şeker, sodyum |
| 4 | Teşvik edilen besinler | NRF9.3'ün dokuzu (E vit eklenecek) |
| 6 | Referans değerler | **TÜBER 2022** (ABD DV ile karşılaştırmalı raporlanacak) |
| 7 | Hesap tabanı | **İkisi de hesaplanacak** (100 g ve hibrit), fark ölçülecek |
| 8 | Telafi | **Tam telafi** — işlenme cezası Y'nin işi, X karışmaz |
| 9 | Y ekseni | FPro: `Y = 100 × (1 + p₁ − p₄) / 2` |
| 9 | `w` | 0,5 ile başla, veriye bakıp gözden geçir |

### Hâlâ açık

- **Yönlendirme kuralı**: etiketsiz bir ürün mutfak ölçeğine mi ana ölçeğe mi
  gidecek? (bkz. adım 2)
- **Güven eşiği**: model emin değilse skor vermemeli. Eşik nasıl belirlenecek?
- **TÜBER'de hangi grup**: referans değerler yaş/cinsiyete göre değişiyor.
  Yetişkin ortalaması mı, en yüksek ihtiyaç mı?

### Kapsam notu

7 numaralı karar (iki taban) ile 2 numaralı karar (iki ölçek) birleşince
dört kombinasyon doğuyor. 5–6 aylık projede dördünü paralel geliştirmek
gerçekçi değil.

**Öneri:** birincil hat = ana ölçek + 100 g tabanı. Diğerleri *duyarlılık
analizi* olarak, birincil hat çalıştıktan sonra üretilir. Böylece hem
karşılaştırma bulgusu elde edilir hem takvim korunur.

---

## 11. TÜRKOMP'ta NOVA nereden gelecek? 🟡

TÜRKOMP 645 gıda içeriyor, 122'si yöresiyle kayıtlı geleneksel gıda —
"kültürel uyarlama" iddiasının somut karşılığı. Ama **NOVA etiketi yok**,
oysa NBS'nin yarısı işlenme eksenine dayanıyor.

Üç yol vardı:

| Yol | Neden olmadı / oldu |
|---|---|
| Elle etiketleme | Yapılabilir (645 insan ölçeğinde) ama öznel. Projenin merkezine "etiketler güvenilir mi" sorusunu koymuşken kendi elle etiketimi sorgusuz kabul etmek tutarsız |
| Modeli koşturmak | LightGBM OFF'un paketli ürünlerinde eğitildi. Çiğ acur ve Van yoğurdu dağılım dışı |
| **Langual'dan türetmek** | TÜRKOMP her gıdaya zaten ~18 Langual kodu atamış; bu kodlar işlenmeyi yapısal olarak taşıyor |

**KARAR: Langual fasetlerinden kural ile türetilecek, doğrulama körlemeli
elle etiketlemeyle yapılacak.** (2026-08-05) — `src/langual.py`

### Neden Langual işe yarayabilir

Langual gıdayı fasetlere ayırıp kodluyor. `H` fasetinin doğrudan alt
terimleri NOVA'nın ekseninin ta kendisi:

> COMPONENT REMOVED · COMPONENT SUBSTITUTED · FOOD MODIFIED ·
> INGREDIENT ADDED · NO TREATMENT APPLIED

NOVA 4'ün tanımı zaten "ev mutfağında kullanılmayan maddelerle
formülasyon" — yani bileşen ikamesi ve ekleme. İşlenme taşıyan fasetler:
`F` (ısıl işlem), `G` (pişirme), `H` (uygulanan işlem), `J` (koruma),
`Z` (ek özellik).

### TUZAK — TÜRKOMP'un Türkçe çevirisine güvenilmez

Sızma zeytinyağının H kodu `H0001`. TÜRKOMP bunu **"İŞLEM UYGULANMAMIŞ"**
diye çevirmiş. Langual'da `H0001 = TREATMENT APPLIED NOT KNOWN` —
yani **"bilinmiyor"**. Aynı fasette `H0003 = NO TREATMENT APPLIED` ayrı bir
kod ve Türkçesi neredeyse aynı ("İŞLEM GÖRMEMİŞTİR").

Çeviriye dayanıp kural yazsaydım zeytinyağını NOVA 1 sayardım. **Kanıt
yokluğu, işlem yokluğu değildir.** Bu yüzden `src/langual.py` içindeki her
kod adı Langual'ın kendi tezorundan alındı, TÜRKOMP'tan değil. Test olarak
da kilitlendi (`test_bilinmiyor_islem_yok_sayilmaz`).

### Kural sırası keyfi değil

Sızma zeytinyağı hem `A0453` (FATS AND OILS) hem `Z0112` (FOOD INDUSTRY
PREPARED) taşıyor. Z0112'ye önce bakan bir kural onu NOVA 4 yapardı.
**Sanayide üretilmiş olmak ultra-işlenmiş olmak değil**; NOVA 2'nin tanımı
zaten "doğadan çıkarılan mutfak bileşeni". Bu yüzden mutfak bileşeni
kontrolü ultra kontrolünden önce geliyor.

Yan bulgu: Langual'ın mutfak bileşeni ayrımı, 2 numaralı kararda PAHO'ya
dayanarak kurduğumuz MBS kapsamıyla örtüşüyor. **MBS tasarımı bağımsız bir
uluslararası standartla dışarıdan doğrulanmış oldu.**

### Çıktı neden tek sayı değil

`H0225` "bileşen eklenmiş" diyor ama neyin eklendiğini söylemiyor — tuzsa
NOVA 3, renklendiriciyse NOVA 4. Alt kodu görmeden ayırt edilemez. Bu
durumda kural `{3, 4}` döndürüyor.

Projenin geri kalanında da böyle yapıyoruz: model emin değilse skor
bastırılmıyor, bant taşınıyor (güven eşiği 0,65; conformal küme). Kural emin
değilse de aynısı olmalı. "Bilmiyorum"u tek sayıya yuvarlamak belirsizliği
yok etmez, gizler.

### Doğrulama tasarımı — henüz koşulmadı

1. Kural yazılır (**bitti**)
2. ~100 TÜRKOMP gıdası NOVA tanımına göre elle etiketlenir — **kural
   yazıldıktan sonra, körlemeli.** Diyetisyen denetim formundaki yöntemin
   aynısı
3. Karışıklık matrisi + sınıf bazlı uyum ölçülür
4. Uyum yüksekse 645 gıdaya uygulanır; düşükse elle etiketlemeye dönülür ve
   bu bir bulgu olarak raporlanır

`kapsam_raporu()` bu işin ilk adımı: kural kaç kayıtta karar verebiliyor?
Kesinlik oranı düşükse kural kullanılamaz demektir.

### Açık kalanlar

- **ACIK-L1** — `A0129` ("rafine ve kısmen rafine edilmiş gıda") adı
  TÜRKOMP çevirisinden alındı, Langual'dan teyit **edilmedi**. Kural bu koda
  dayanacaksa önce teyit edilmeli.
- **ACIK-L2** — NOVA 2 kümesinde şu an yalnızca yağ ekseni (`A0453`) var.
  Tuz ve şeker ürün tipi kodları veri gelince eklenecek.
- **J fasetinin doluluğu şüpheli.** TÜRKOMP çiğ acura `J0001` (koruma
  bilinmiyor) vermiş; `J0003` (koruma yok) beklenirdi. Faset zayıf
  doldurulmuşsa NOVA 1 ayrımı bu eksenden yapılamaz. 645 gıdanın kod
  dağılımı görülmeden bilinemez.

### Lisans — bu kararı bloklayan şey

TÜRKOMP verisi ücretsiz erişilebilir ama **"izinsiz kopyalanması ve
dağıtılması yasaktır"**. Ticari kullanım (bilgisayar programı veya internet
sitesi) sözleşmeye ve yıllık ücrete tabi: 645 gıdanın tamamı için 2026
fiyatı **176.065 TL/yıl + %20 KDV**. Yetkili kurum Bursa Gıda ve Yem Kontrol
Merkez Araştırma Enstitüsü.

Bu, Faz 6'yı (FastAPI + ILND) doğrudan etkiliyor. Langual araştırmasının
şimdi yapılmasının sebebi de bu: kural yürümüyorsa lisans kararı verilmeden
önce bilinmeli.

---

## 12. `w` ağırlığı: neye göre seçildi ✅

`NBS = w·X + (1−w)·Y` — besin ekseni ile işlenme ekseninin göreli ağırlığı.
Şu ana kadar `w = 0,5` idi ve gerekçesi yoktu: "eşit ağırlık, nötr başlangıç."

**KARAR: `w = 0,5` korunuyor — artık ölçülmüş bir denge noktası olarak.**
(2026-08-05) — `src/agirlik.py`, `reports/agirlik.json`

### Önce: dış ölçüte karşı optimizasyon neden yapılamaz

İlk refleks `w`'yi bir dış ölçüte karşı optimize etmekti. Ölçtüm:

| Dış ölçüt | En iyi `w` | Neden |
|---|---|---|
| Nutri-Score | **0,93** | X ile neredeyse aynı besinleri kullanıyor |
| Katkı sayısı | **0,00** | NOVA ile birlikte hareket ediyor |
| NOVA grubu | **0,00** | Y zaten NOVA'dan türetiliyor |

**Her ölçüt kendi eksenini geri veriyor.** Nutri-Score'a göre optimize
etseydim `w = 1` çıkardı ve "işlenme önemsiz" demiş olurdum — oysa bunu veri
söylemedi, kurulum söyledi.

Bu, bildiriyi bozan hatanın aynı sınıfı: cevabı zaten içeren bir kuruluma
cevabı sordurmak. İkinci kez aynı tuzağa düşmemek için buraya yazıyorum.

### Bunun yerine sorulan soru

*"Hangi `w` doğru?"* değil — bu soru dış doğruluk olmadan cevaplanamaz.
*"Hangi `w` iki ekseni de canlı tutuyor?"* — bu cevaplanabilir.

Her ekseni kendi ulaşabildiği en iyi uyuma göre normalize edip, **en zayıf
eksenin en yüksek olduğu noktayı** arıyorum (maksimin). Yani skorun iki bilgi
kaynağından birine çökmesini engelleyen nokta.

Normalizasyon şart: katkı sayısı zaten Nutri-Score'dan zayıf bir sinyal; ham
korelasyonları karşılaştırsaydım maksimin her zaman güçlü ekseni seçerdi ve
ölçüm bir şey ölçmemiş olurdu. Bu bir testle kilitli
(`test_normalize_etmeden_zayif_eksen_hep_kaybeder`).

### Sonuç

```
X–Y korelasyonu   0,434     iki eksen gerçekten farklı bilgi taşıyor
w*                0,520     maksimin denge noktası
bootstrap %5–95   [0,520 – 0,525]
```

`w* = 0,52`, `0,5`'ten istatistiksel olarak ayırt edilebiliyor. Ama pratik
fark yok:

| | |
|---|---|
| Sıralama korelasyonu | **0,9995** |
| Ortalama sapma | 0,63 puan |
| En büyük sapma | 2,00 puan |

0,02'lik bir kayma için bütün sayıları yeniden üretmek gürültüyü bilgi
sanmak olurdu. `w = 0,5` kalıyor.

**Kazanılan şey:** `w = 0,5` artık "nötr başlangıç" değil. Ölçüldü, denge
noktasının 0,02 içinde çıktı, ve neden orada olduğu yazılı.

### Sınırlılık

Maksimin de bir tercih, bir keşif değil. *"İki eksen de canlı kalsın"* bir
değer yargısı — savunulabilir ama veriden çıkmıyor.

`w`'nin gerçek cevabı insan yargısından gelir. **Diyetisyen denetimi (301
ürün) döndüğünde**, uzman sıralamasına karşı optimize edilerek bulunabilir.
O zamana kadar bu en iyisi ve raporda böyle sunulmalı.

---

## Kaynakça (bu dosyada kullanılanlar)

- Drewnowski, A., & Fulgoni, V. L. (2021). Perspective: How to develop nutrient
  profiling models intended for global use: a manual. *Advances in Nutrition.*
  https://pmc.ncbi.nlm.nih.gov/articles/PMC8166553/
- Fulgoni, V. L., Keast, D. R., & Drewnowski, A. (2009). Development and
  validation of the nutrient-rich foods index. *J Nutr, 139*(8), 1549–1554.
  https://doi.org/10.3945/jn.108.101360
- Menichetti, G., Ravandi, B., Mozaffarian, D., & Barabási, A.-L. (2023).
  Machine learning prediction of the degree of food processing.
  *Nature Communications, 14*, 2312. https://doi.org/10.1038/s41467-023-37457-1
- PAHO (2016). *Pan American Health Organization Nutrient Profile Model.*
  https://iris.paho.org/handle/10665.2/18621
- Sarda, B., Julia, C., et al. (2024). Complementarity between the updated
  Nutri-Score and the NOVA classification.
  https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10897572/
- LanguaL™ (2017). *The LanguaL Thesaurus — Systematic Display.* Danish Food
  Informatics. https://www.langual.org/langual_thesaurus.asp
- TÜRKOMP (2026). *Ulusal Gıda Kompozisyon Veri Tabanı.* TÜBİTAK TARAL 1007
  proje no. 107G208. https://turkomp.tarimorman.gov.tr/
  (veri kullanım koşulları: `/useofdata`)
- T.C. Sağlık Bakanlığı (2022). *Türkiye Beslenme Rehberi (TÜBER) 2022.*
  https://hsgm.saglik.gov.tr/media/attachments/2025/05/12/turkiye-beslenme-rehberi-2022.pdf
