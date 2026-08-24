# NBS — Plan

Beslenme Denge Skoru (BDS/NBS) modeli. Bu dosya "neyin nerede yaşadığı" ve
"hangi sırayla yapıldığı" sorularının tek cevabı. Kafada tutulmaz, buraya bakılır.

---

## 1. Neyin nerede yaşadığı

```
nbs-model/
├── data/
│   ├── raw/          OFF dump. DOKUNULMAZ. Bir kez iner, hiç değişmez.
│   ├── interim/      Ara ürünler (parquet). Silinebilir, script yeniden üretir.
│   └── processed/    Eğitime hazır, dondurulmuş kümeler.
│
├── src/
│   │  — hat: veriden skora
│   ├── config.py         sabitler, referans değerler, ACIK-* işaretleri
│   ├── prepare.py        dump -> parquet
│   ├── profile.py        veri profili, doluluk, dağılım
│   ├── dataset.py        marka bazlı bölme, eğitim kümesi
│   ├── features.py       özellik üretimi + KAYIT DEFTERİ
│   ├── nbs.py            BDS formülü — öğrenilmez, hesaplanır
│   ├── model.py          NOVA sınıflandırıcı (LightGBM)
│   ├── skorla.py         uçtan uca skorlama
│   ├── mutfak.py         mutfak ölçeğine yönlendirme
│   │
│   │  — denetim: sonuca güvenilir mi
│   ├── kalibrasyon.py    güven eşiği + belirsizlik bandı
│   ├── conformal.py      kalibre kapsama garantisi (LAC)
│   ├── etiket_denetimi.py    NOVA etiketi tanımla çelişiyor mu
│   ├── etiket_gurultusu.py   confident learning
│   ├── duyarlilik.py     skor referans seçimine dayanıklı mı
│   ├── usda.py           besin değerlerinin dış kaynakla karşılaştırması
│   ├── denetim_formu.py  diyetisyen için körlemeli form üretici
│   └── x_rapor.py        rapor için sayı/figür toplayıcı
│
├── tests/
│   ├── test_data.py     veri sözleşmesi (satır sayısı, tip, aralık)
│   ├── test_leakage.py  SIZINTI KAPISI
│   └── test_nbs.py      formül davranışı (monotonluk, sınırlar)
│
├── reports/          figürler, tablolar, *.json sonuçları.
│                     Koddan yeniden üretilir.
├── docs/
│   ├── off_columns.txt  211 kolonluk envanter
│   ├── decisions.md     karar günlüğü — neden öyle yaptık
│   └── rapor/           teknik rapor üretici (belge.js) — sürüm 1.3
│
├── PLAN.md           bu dosya
└── MANIFEST.md       veri kaydı: kaynak, tarih, hash, satır sayısı
```

### Kurallar

1. **`data/` git'e girmez.** Repoda yalnızca `MANIFEST.md`'deki hash durur.
   Veri kaybolursa manifest'ten yeniden indirilir.
2. **`raw/` asla düzenlenmez.** Temizlik `interim/`de olur. Ham veriye dokunan
   her düzeltme, geri alınamayan bir bilgi kaybıdır.
3. **`reports/` çıktıdır, kaynak değildir.** Elle düzenlenen figür yoktur;
   figür değişecekse script değişir.
4. **Notebook'tan kod çıkmaz.** Keşif notebook'ta olur, kalıcı olan her şey
   `src/` altına taşınır. Aksi hâlde sonuçlar tekrar üretilemez.

---

## 2. Hangi teknik nerede

| Katman | Ne kullanılır | Neden |
|---|---|---|
| Veri okuma | DuckDB + Parquet | 4,5M satır RAM'e sığmaz; DuckDB diskten okur |
| Özellik | pandas | Kesişim kümesi (454K) RAM'e rahat sığar |
| Model | LightGBM | Büyük tabular veride hızlı; bildiride de bu kullanıldı |
| Baz çizgi | sklearn DummyClassifier + LogisticRegression | Kıyas olmadan doğruluk anlamsız |
| Test | pytest | Sızıntı kapısı testtir, disiplin değil |
| Servis (sonra) | FastAPI | ILND'nin tüketeceği katman |

**Kullanılmayacaklar ve nedeni:**
- GPU — LightGBM tabular veride CPU'da koşar. Bütçedeki GPU kalemi
  hiperparametre aramasıyla gerekçelendirilmeli, eğitimle değil.
- Derin öğrenme / BERT — `ingredients_text` %55 dolu ve cazip, ama tek başına
  ayrı bir proje. Gelecek çalışma.
- Kendi yazdığımız CSV okuyucu — OFF dosyası tab-delimited ve tırnak kaçışı
  tutarsız; DuckDB'nin okuyucusu bu işi zaten çözüyor.

---

## 3. Sıra

Her faz bir öncekinin üstüne biner. Faz atlanmaz.

### Faz 0 — Temel ✅ TAMAM
- [x] Repo + gitignore (veri kapısı çalışıyor, testle doğrulandı)
- [x] OFF dump indi: 4.535.553 ürün, bütünlük doğrulandı
- [x] Parquet'e çevrildi: 157 MB, 31 kolon, satır kaybı yok
- [x] İlk profil: eğitilebilir küme 454.172, baz çizgi %59,99

### Faz 1 — Sözleşme ✅ TAMAM
Amaç: veri bir daha sessizce değişmesin.
- [x] `MANIFEST.md` — kaynak URL, indirme tarihi, SHA256, satır sayısı
- [x] `tests/test_data.py` — veri sözleşmesi; formüldeki her besin filtrede olmalı
- [x] `data/processed/` — marka bazlı bölme, grup sızıntısı denetimiyle

### Faz 2 — Özellik defteri + sızıntı kapısı ✅ TAMAM
Amaç: R²=0,999 bir daha sessizce olmasın.
- [x] `src/features.py` — özellik kayıt defteri, rol bazlı (girdi/sızıntı/kıyas)
- [x] `src/nbs.py` — formül tek yerde, öğrenilmez
- [x] `tests/test_leakage.py` — kayıtsız kolon model matrisine giremez

### Faz 3 — Doğru olanı kur ✅ TAMAM
**Hedef değişti.** Başta "bildiriyi yeniden üret" yazıyordu. Eski kod
incelenince o hedefin anlamsız olduğu görüldü: bildirideki sayılar dairesel
bir kurulumdan çıkmıştı (hedef, modele verilen oranların ağırlıklı toplamıydı).
Aynı daireyi yeniden üretmek doğru olanı üretmek değildir.

Yeni hedef: daireyi kırıp doğrusunu kurmak.
- [x] Baz çizgi modelleri (çoğunluk sınıfı %59,99, lojistik regresyon %70,66)
- [x] LightGBM NOVA sınıflandırıcı — **%83,78**, makro F1 0,849
- [x] Model yalnızca NOVA tahmin ediyor; NBS formülden hesaplanıyor
- [x] Uçtan uca skorlama — 889.291 ürün

### Faz 4 — Gerçek katkı 🟡 KOD TARAFI BİTTİ
Kalan tek iş kod değil, dışarıdan uzman değerlendirmesi.
- [x] Etiket denetimi: tanımsal çelişki %0,90, model-etiket ayrışması %10,64.
      **Formdaki %58 iddiası desteklenmedi.**
- [x] Belirsizlik bandı: model emin değilse skor bastırılmıyor, bant taşınıyor
- [x] Güven eşiği 0,65 — ölçülerek seçildi
- [x] Duyarlılık analizi: skor referans seçimine dayanıklı (ρ > 0,98)
- [x] Conformal prediction (LAC) — α=0,10'da kapsama %90,55, ortalama küme
      boyutu 1,18. Garanti **marjinal**: sınıf 3'te kapsama %84,44'e düşüyor,
      bu `reports/conformal.json` içinde açıkça raporlanıyor.
- [x] Gürültülü etiketle öğrenme (confident learning) — 29.291 ürün şüpheli
      (%6,45). Temizleyip yeniden eğitmek makro F1'i 0,835 → 0,842 taşıdı.
      Kazanç küçük; asıl değeri **hangi etiketin şüpheli olduğunu** vermesi.
- [x] USDA çapraz doğrulama — 4.177 eşleşen üründe medyan fark tüm besinlerde
      ~0. **Sistematik sapma yok.** Düşük eşleşme oranı (%0,92) coğrafi:
      USDA yalnızca ABD, OFF'un %46'sı Fransa.
- [ ] **Diyetisyen denetimi** — form hazır (`reports/nova_denetim_formu.xlsx`),
      301 öncelikli ürün bekliyor. Kodla ilerlemiyor, uzman girdisi gerekiyor.
- [x] Eksik veri tahmini — lif darboğazı. Kapsama %19,8 → **%31,3**
      (kapılı, teslim edilebilir). `src/eksik_veri.py`
      Çalışmayan yer: lif ≥ 10 g olan ürünlerde kapsama %53,5; üç konformal
      sürümü de düzeltmedi. Kepekli tahıl, baklagil, kuru meyve doğru
      skorlanamıyor.
- [ ] **Metinden skor bandı** — ürünlerin %51,5'inde hiç besin verisi yok,
      orada tahmin edilecek girdi de yok. Ama isim neredeyse her üründe var.
      "Çikolatalı kurabiye" + marka, dar bir NBS bandını zaten belirliyor.
      Çıktı tek sayı değil geniş bant olur; bant mekanizması zaten kurulu,
      üçüncü bir belirsizlik kaynağı eklenir. Reddetmek yerine belirsizliği
      taşımak — projenin baştan beri yaptığı şey.
      *Değerli olduğu yer uçlar:* "15–35" net mesaj verir, "20–60" vermez.
      *Zorluk:* OFF ürün adları çok dilli ve dağınık; temizlik işin yarısı.
      *Dayanak:* içindekiler metninden NOVA sınıflandırması literatürde
      F1 0,979'a çıkmış — metin sinyali besin değerlerinden güçlü olabilir,
      çünkü NOVA'nın tanımı zaten içindekiler listesine bakıyor.

### Faz 5 — TÜRKOMP
- [ ] Eşleştirme katmanı: TÜRKOMP gıda bazlı, OFF ürün bazlı, NOVA etiketi yok
- [ ] Kültürel uyarlama sonuçlarının karşılaştırması

### Faz 6 — Servis
- [ ] FastAPI; ILND ayrı repo olarak tüketir

---

## 4. Faz 3'ün hedefi neden değişti

Başlangıçta plan şuydu: *"yenilik yapmadan önce bildirinin sonucunu yeniden
üret."* Mantıklı bir disiplindi — eldeki sonuç tekrar üretilemiyorsa üstüne
bir şey inşa etmek anlamsızdır.

Ama eski kod okunduğunda bildirideki sayıların **dairesel bir kurulumdan**
çıktığı görüldü. Hedef değişken (NBS), modele girdi olarak verilen oranların
ağırlıklı toplamıydı; model besin profilinden kalite öğrenmiyor, formülü
ezberliyordu.

Bu teşhis aslında kodun kendisinde yazılıydı:

> `# ML imiz için x bileşeni değişmelidir, y x ten çıkarılan formüllerle`
> `# oluşuyor zaten`

O yüzden "yeniden üret" hedefi bırakıldı. Aynı daireyi tekrar çizmek
doğrulama değil, hatayı tekrarlamaktır. Yerine "doğru olanı kur" kondu ve
sonuç bildirininkinden **16,5 puan daha iyi** çıktı (%83,78 vs %67,3) —
üstelik marka bazlı bölmeyle, yani daha zor koşullarda.

---

## 5. Açık kararlar

**Kapananlar:**
- ~~BDS formülünün tam tanımı~~ → `src/nbs.py`, kaynaklarıyla (`docs/decisions.md`)
- ~~Güven eşiği~~ → 0,65, ölçülerek
- ~~Yönlendirme kuralı~~ → `p₂ ≥ 0,5` mutfak ölçeğine
- ~~`w` = 0,5 kalacak mı~~ → kalıyor, artık ölçülmüş gerekçesiyle
  (`src/agirlik.py`). Maksimin denge noktası w\* = 0,52; fark gürültü
  mertebesinde (ρ = 0,9995). Kesin cevap diyetisyen denetimiyle gelecek.

**Açık kalanlar:**

1. **Mikro besinler ana profile girecek mi?** 228.087 üründe tam profil
   (makro + 9 mikro) hesaplanabiliyor. Şu an birincil hat makro profili
   kullanıyor. Tam profile geçmek "makro ve mikro" iddiasını doğrular ama
   kümeyi yarıya indirir. Duyarlılık analizi tam profil için de koşulmalı.
2. **Arketip ağırlıkları kim belirliyor?** Diyetisyen mi, literatür mü?
   Kullanıcı anketi ise **etik kurul onayı gerekir** — formda "gerekmez"
   işaretli, bu çelişki iş paketi başlamadan çözülmeli.
3. **Kadın demir aralığı** (11–16 mg), **çinko-fitat bağımlılığı**,
   **şeker referansı** (TÜBER sayısal sınır vermiyor) — `src/config.py`
   içinde ACIK-1, ACIK-2, ACIK-3 olarak işaretli.

---

## 6. Yayına taşınmaması gerekenler

Başvuru formu onaylandı ve değişmiyor. Ama aşağıdakiler **makaleye
taşınmamalı**; makale henüz yazılmadı.

| İfade | Ölçülen gerçek |
|---|---|
| "1,26 milyon üründe doğrulandı" | 1,26M temizlenmiş veri boyutuydu; eğitim kümesi 454.172 |
| "NOVA etiketlerinde %58 tutarsızlık" | Tanımsal çelişki %0,90; model-etiket ayrışması %10,64 |
| "50'den fazla türetilmiş özellik" | Bildiride 4 oran; bugünkü hatta 8 |
| Arora atfı | Yazar adları hatalı — doğrusu Arora, N. … Bagler, G. |
| "sustainability impact derived from NOVA" | İngilizcede çevresel ayak izi demek; kastedilen uzun vadeydi |
| Baz çizgi raporlanmamış | %59,99 — bu sayı olmadan doğruluk yorumlanamaz |

Bunların hiçbiri yayınlanmış bildiride sayısal olarak geçmiyor (%58 yalnızca
formda). Yani düzeltilecek bir yayın yok; sadece tekrarlanmaması gereken
ifadeler var.
