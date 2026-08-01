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
│   ├── prepare.py    dump -> parquet                        [YAZILDI]
│   ├── profile.py    veri profili, doluluk, dağılım         [YAZILDI]
│   ├── features.py   özellik üretimi + KAYIT DEFTERİ
│   ├── nbs.py        BDS formülü — öğrenilmez, hesaplanır
│   ├── model.py      NOVA sınıflandırıcı
│   └── evaluate.py   metrikler + baz çizgi karşılaştırması
│
├── tests/
│   ├── test_data.py     veri sözleşmesi (satır sayısı, tip, aralık)
│   ├── test_leakage.py  SIZINTI KAPISI
│   └── test_nbs.py      formül davranışı (monotonluk, sınırlar)
│
├── reports/          figürler, tablolar. Koddan yeniden üretilir.
├── docs/
│   ├── off_columns.txt  211 kolonluk envanter            [VAR]
│   └── decisions.md     karar günlüğü — neden öyle yaptık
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
- [x] Parquet'e çevrildi: 155 MB, 30 kolon, satır kaybı yok
- [x] İlk profil: eğitilebilir küme 454.230, baz çizgi %59,12

### Faz 1 — Sözleşme
Amaç: veri bir daha sessizce değişmesin.
- [ ] `MANIFEST.md` — kaynak URL, indirme tarihi, SHA256, satır sayısı
- [ ] `tests/test_data.py` — beklenen satır sayısı, kolon tipleri, değer aralıkları
- [ ] `data/processed/` — eğitim kümesini dondur (kod bazlı, tekrarlanabilir split)

### Faz 2 — Özellik defteri + sızıntı kapısı
Amaç: R²=0,999 bir daha sessizce olmasın.
- [ ] `src/features.py` — her özellik "BDS'ye cebirsel bağlı mı?" etiketiyle kayıtlı
- [ ] `src/nbs.py` — BDS formülü tek yerde tanımlı
- [ ] `tests/test_leakage.py` — bağımlı özellik model girdisine giremez

### Faz 3 — Bildiriyi yeniden üret  ← EN ÖNEMLİ FAZ
Amaç: yenilik yapmadan önce mevcut sonucu doğrula.
- [ ] Baz çizgi modelleri (çoğunluk sınıfı, lojistik regresyon)
- [ ] LightGBM NOVA sınıflandırıcı
- [ ] Hedef: genel doğruluk ~%67, NOVA 2 recall ~%95
- [ ] Sonuç tutmazsa **dur ve nedenini bul** — sonraki fazlara geçme

### Faz 4 — Gerçek katkı
Faz 3 yeşilse başlar. İkisi zorunlu, üçüncüsü fırsat:
- [ ] Etiket gürültüsü: NOVA etiketlerindeki tutarsızlığı ölç ve modelle
      (formdaki %58 iddiasının kanıtı buradan çıkar)
- [ ] Belirsizlik: kalibre olasılık + conformal aralık
      (BDS'nin hata payı buradan çıkar)
- [ ] (opsiyonel) Eksik veri tahmini — kullanılabilir kümeyi büyütür

### Faz 5 — TÜRKOMP
- [ ] Eşleştirme katmanı: TÜRKOMP gıda bazlı, OFF ürün bazlı, NOVA etiketi yok
- [ ] Kültürel uyarlama sonuçlarının karşılaştırması

### Faz 6 — Servis
- [ ] FastAPI; ILND ayrı repo olarak tüketir

---

## 4. Faz 3 neden en önemli faz

Yeni bir şey eklemeden önce eldeki sonucun tekrar üretilebildiğini görmek
zorundayız. Üretilemezse geri kalan her şey kumun üstüne inşa edilir.

Ayrıca faz 3 bir soruyu cevaplıyor: bildirideki %67,3 hangi kümede ölçüldü?
Bugünkü ölçüme göre eğitilebilir küme 454.230 satır, bildiri ise 1,26 milyon
diyor. İki sayı aynı şeyi göstermiyor. Faz 3 bunu netleştirir.

---

## 5. Açık kararlar

Kod yazmadan önce cevaplanması gerekenler:

1. **Mikro besinler BDS'ye girecek mi?** 238.631 üründe makro+NOVA+4 mikro
   birden dolu. Girerse "makro ve mikro" iddiası doğru olur, küme küçülür.
   Girmezse iddia metinden çıkarılmalı.
2. **BDS formülünün tam tanımı ne?** Ağırlıklar nereden geliyor, hangi
   kılavuza dayanıyor? `src/nbs.py` yazılmadan önce yazılı olmalı.
3. **Arketip ağırlıkları kim belirliyor?** Diyetisyen mi, literatür mü?
   Kullanıcı anketi ise etik kurul onayı gerekir.

---

## 6. Formla ilişkisi

Bu plandan çıkan sonuçlar BAP formundaki şu maddeleri düzeltecek:

| Bulgu | Formda düzeltilecek yer |
|---|---|
| Eğitilebilir küme 454K, 1,26M değil | Yöntem, ön çalışma bulguları |
| Baz çizgi %59,12 | Yöntem — raporlanmalı, şu an yok |
| Arora atfı hatalı (yazarlar yanlış) | Kaynakça |
| Mikro besin verisi mevcut | Özet, özgün değer |
| %58 etiket tutarsızlığı kanıtı | Faz 4 çıktısı; kanıtlanana kadar yumuşatılmalı |
