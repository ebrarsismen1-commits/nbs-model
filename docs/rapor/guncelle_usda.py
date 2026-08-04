"""belge.js'e USDA bolumunu ekler ve surum 1.2'ye tasir.

Kullanim (depo kokunden):
    python docs/rapor/guncelle_usda.py
"""

import io
from pathlib import Path

p = Path(__file__).resolve().parent / "belge.js"
s = io.open(p, encoding="utf-8").read()


def degistir(eski, yeni, ad):
    global s
    assert eski in s, f"bulunamadi: {ad}"
    s = s.replace(eski, yeni)
    print(f"  ok  {ad}")


USDA_BOLUM = r'''  h2("5.9 USDA ile çapraz doğrulama"),
  p("Bu noktaya kadar tüm veri tek kaynaktan geliyordu. O kaynağın sistematik bir sapması varsa model onu öğrenmiş olur ve bunu bilmek gerekir. USDA FoodData Central ikinci bir göz olarak kullanıldı."),
  p("İki kaynağın doğası farklıdır. Open Food Facts topluluk katkısıdır; gönüllüler ürün etiketinden okuyup girer. USDA ise üretici beyanına dayanır; marka kendi resmî bildirimini yapar. Aynı ürünün iki kaynakta farklı değeri varsa, bu farkın sistematik mi rastgele mi olduğu ölçülebilir."),
  h3("Eşleştirme"),
  p("Eşleştirme barkod üzerinden yapıldı. İki teknik ayrıntı sonucu belirledi."),
  tablo(["Sorun", "Çözüm"], [
    ["Barkod biçimi", "On iki haneli UPC-A ile on üç haneli EAN-13 aynı ürünü\ngösterebiliyor; aradaki tek fark baştaki sıfır. Rakam\ndışı karakterler atılıp baştaki sıfırlar kırpıldı."],
    ["Birim farkı", "USDA mineralleri miligram, A vitaminini mikrogram veriyor;\nOFF hepsini gram tutuyor. Çevrilmeden karşılaştırma\nyapılsaydı sodyum bin kat farklı görünecekti."],
  ], [2000, 7026]),
  ...bosluk(),
  h3("Sonuç: sistematik sapma yok"),
  tablo(["Besin", "n", "Medyan fark", "Tam uyuşan", "Korelasyon"], [
    ["Protein", "4.163", "+0,000", "%66,1", "0,9916"],
    ["Yağ", "4.172", "+0,000", "%64,2", "0,9965"],
    ["Karbonhidrat", "4.171", "+0,000", "%56,7", "0,9938"],
    ["Şeker", "4.012", "+0,000", "%62,5", "0,9955"],
    ["Lif", "3.814", "+0,000", "%48,0", "0,9795"],
    ["Doymuş yağ", "3.832", "+0,000", "%67,0", "0,9945"],
    ["Sodyum", "4.097", "+0,000", "%62,9", "0,9945"],
    ["Enerji", "4.170", "+0,000", "%26,5", "0,9925"],
  ], [2000, 1300, 1900, 1900, 1926]),
  ...bosluk(),
  p("Medyan fark her besinde tam sıfır. Ürünlerin yaklaşık %60’ı iki kaynakta birebir aynı değeri taşıyor. Korelasyonlar, ölçüm temeli uyuşmazlığı içeren uç %5 kırpıldıktan sonra hesaplanmıştır."),
  kutu("Bu ne anlama geliyor", [
    "Open Food Facts’in besin verileri, üretici beyanına dayanan USDA ile eşleştikleri yerde tutuyor. Modelin öğrendiği şey bir topluluk sapması değil.",
    "Bu, tek kaynağa bağımlılık eleştirisine verilecek somut cevaptır.",
  ]),
  ...bosluk(),
  h3("İlk analiz yanlıştı — düzeltildi"),
  p("İlk sürümde ortalama fark kullanılmıştı ve sonuç şuydu: sekiz besinden altısında “sistematik sapma var”. Bu yanlıştı."),
  p("Ortalama, uç değerlerden etkilenir. Eşleşen kayıtlarda bir avuç ürün ortalamayı sürüklüyordu. Üstelik o uç değerler veri hatası bile değildi:"),
  kod([
    "urun                                    OFF     USDA     fark",
    "MOCHA LATTE                             7.0     83.3     76.3",
    "Vanilla Flavor Latte Macchiato          4.0     66.7     62.7",
    "Mocha Capsules Of Whole Milk Powder     5.0     41.7     36.7",
    "Skinny Cappuccino Capsules              5.0     38.5     33.5",
  ], "En büyük uyuşmazlıklar — protein, g/100g"),
  ...bosluk(),
  p("Desen açık: hepsi toz kahve kapsülü. USDA kuru tozu, Open Food Facts hazırlanmış içeceği ölçüyor. Farklı ölçüm temeli, yanlış veri değil. Medyana geçilince sapma tamamen kayboldu."),
  kutu("Yöntemsel ders", [
    "Uç değerlerin baskın olduğu bir dağılımda ortalama fark, sistematik sapmanın göstergesi değildir. Robust ölçüm (medyan) kullanılmalıdır.",
    "Bu hata raporun ilk sürümünde vardı ve düzeltildi. Kod içinde de gerekçesiyle birlikte belgelenmiştir.",
  ], UYARI),
  ...bosluk(),
  h3("Eşleşme oranı düşük — sebebi coğrafi"),
  tablo(["Ölçüm", "Değer"], [
    ["OFF modellenebilir küme", "454.172"],
    ["ABD pazarındaki ürünler", "43.631 (%9,61)"],
    ["Eşleşen", "4.177 (%0,92)"],
    ["ABD ürünlerinin eşleşme oranı", "%9,6"],
  ], [4400, 4626]),
  ...bosluk(),
  p("USDA yalnızca ABD pazarını kapsıyor. Open Food Facts’in modellenebilir kümesi ise %45,96 Fransa, %11,20 Almanya, %8,09 ABD. İki veri tabanı farklı pazarları kapsadığı için kesişimin küçük olması doğaldır; bu bir kod hatası değildir."),
  p("Plana yazılan on bin eşleşme kapısı bu nedenle aşılamadı. Kapı, gerekçesiyle birlikte raporlanmakta ve gizlenmemektedir. Eşleşen dört bin ürün, sistematik sapma testi için yeterli büyüklüktedir."),

'''

# 5.9'u 6. bolumun onune ekle
SON = "Mekanizma çalışıyor, etkisi küçük.\"),\n\n);"
assert SON in s, "5. bolumun sonu bulunamadi"
s = s.replace(SON, "Mekanizma çalışıyor, etkisi küçük.\"),\n\n" + USDA_BOLUM + ");")
print("  ok  5.9 USDA bolumu")

# Kapak
degistir('text: "Sürüm 1.1  ·  4 Ağustos 2026"',
         'text: "Sürüm 1.2  ·  4 Ağustos 2026"', "kapak surum")
degistir('text: "Depo: nbs-model  ·  16 commit  ·  64 test"',
         'text: "Depo: nbs-model  ·  18 commit  ·  64 test"', "kapak commit")

# Ozet tablosuna USDA satiri
degistir('''    ["Belirsizlik kapsaması", "%90,55", "hedef %90 — garanti tuttu"],''',
         '''    ["Belirsizlik kapsaması", "%90,55", "hedef %90 — garanti tuttu"],
    ["USDA ile uyum", "medyan fark 0", "sistematik sapma yok"],''',
         "ozet tablo USDA")

# 6.1 kapananlara USDA ekle
degistir('''    ["Etiket gürültüsü", "Confident learning; 29.291 şüpheli, temizlik +0,26 puan."],''',
         '''    ["Etiket gürültüsü", "Confident learning; 29.291 şüpheli, temizlik +0,26 puan."],
    ["USDA çapraz doğrulama", "4.177 üründe eşleştirildi; medyan fark sıfır, sistematik\\nsapma yok. Düşük eşleşme oranı coğrafi."],''',
         "6.1 USDA")

# 6.2 kalan aciklardan USDA'yi cikar
degistir('''    ["USDA çapraz doğrulama", "Başvuruda söz verildi, hiç\\ndokunulmadı.", "Orta — tek kaynak\\ngürültüsü"],
    ["TÜRKOMP entegrasyonu"''',
         '''    ["TÜRKOMP entegrasyonu"''', "6.2 USDA cikarildi")

# Is paketi 1.3
degistir('  h3("İş Paketi 1.3 — USDA çapraz doğrulama"),',
         '  h3("İş Paketi 1.3 — USDA çapraz doğrulama  ✔ TAMAMLANDI"),', "IP 1.3")

# Takvim notu
degistir(
    '"Dalga I’in beş iş paketinden ikisi (güven eşiği, duyarlılık analizi) ve Dalga II’nin dört iş paketinden ikisi (conformal prediction, gürültülü etiketle öğrenme) tamamlandı.",',
    '"Dalga I’in beş iş paketinden üçü (güven eşiği, duyarlılık analizi, USDA çapraz doğrulama) ve Dalga II’nin dört iş paketinden ikisi (conformal prediction, gürültülü etiketle öğrenme) tamamlandı.",',
    "takvim notu")
degistir(
    '"Kalan iki teknik madde USDA çapraz doğrulama ve TÜRKOMP entegrasyonu; diyetisyen denetimi ise dış girdi bekliyor. Süre tahminleri buna göre yeniden değerlendirilebilir.",',
    '"Kod tarafında kalan tek teknik madde TÜRKOMP entegrasyonu; diyetisyen denetimi dış girdi bekliyor. Faz 4 fiilen tamamlandı ve süre tahminleri buna göre yeniden değerlendirilmelidir.",',
    "takvim notu 2")

# Dosya envanteri
degistir('''    ["src/duyarlilik.py", "163", "Referans seçimi duyarlılık analizi"],''',
         '''    ["src/duyarlilik.py", "163", "Referans seçimi duyarlılık analizi"],
    ["src/usda.py", "232", "USDA çapraz doğrulama"],''', "envanter usda.py")
degistir('''    ["reports/duyarlilik.json", "—", "Varyant karşılaştırma sonuçları"],''',
         '''    ["reports/duyarlilik.json", "—", "Varyant karşılaştırma sonuçları"],
    ["reports/usda_karsilastirma.json", "—", "USDA uyum metrikleri"],''',
         "envanter usda.json")

# Kapanis
degistir("Bu belge nbs-model deposunun 4 Ağustos 2026 tarihli durumunu (commit f27f08d) yansıtır.",
         "Bu belge nbs-model deposunun 4 Ağustos 2026 tarihli durumunu (commit 0de520f) yansıtır.",
         "kapanis")

io.open(p, "w", encoding="utf-8").write(s)
print("\nbelge.js surum 1.2'ye guncellendi")
