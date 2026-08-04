"""Rapor uslubunu birinci sahisa cevirir. Surum 1.3.

Kullanim (depo kokunden):
    python docs/rapor/guncelle_uslup.py
"""

import io
from pathlib import Path

p = Path(__file__).resolve().parent / "belge.js"
s = io.open(p, encoding="utf-8").read()


def dg(eski, yeni, ad):
    global s
    if eski not in s:
        print(f"  ATLANDI  {ad}")
        return
    s = s.replace(eski, yeni)
    print(f"  ok       {ad}")


# ── Yonetici ozeti ───────────────────────────────────────────────────
dg('p("Bu belge, Beslenme Denge Skoru (NBS) projesinin teknik durumunu ve önümüzdeki 18 aylık yol haritasını kaydeder. Amacı iki yönlü: bugüne kadar ne yapıldığını, hangi kararın neye dayandığını ve hangi kodun nerede durduğunu belgelemek; bundan sonra neyin hangi sırayla yapılacağını adım adım tanımlamak."),',
   'p("Bu belgede projenin şu anki durumunu ve önümüzdeki 18 ay için planımı yazdım. İki işe yarıyor: bugüne kadar ne yaptığımı, hangi kararı neye dayanarak verdiğimi ve hangi kodun nerede durduğunu kaydetmek; bir de bundan sonra neyi hangi sırayla yapacağımı belirlemek."),',
   "ozet giris")

dg('p("Paketli gıdaların kalitesini iki bağımsız eksende ölçüp tek bir sürekli skorda birleştiriyor:"),',
   'p("Paketli gıdaların kalitesini iki ayrı eksende ölçüp tek bir skorda birleştiriyorum:"),',
   "ozet ne yapiyor")

dg('p("Bu iki eksen farklı şeyler ölçüyor. Bir protein barı besin açısından zengin olabilir ama ultra işlenmiştir; zeytinyağı minimal işlenmiştir ama tek başına besin çeşitliliği sunmaz. Tek eksenli sistemler (Nutri-Score yalnız besin, NOVA yalnız işleme) bu ayrımı kaybediyor."),',
   'p("Bu ikisi farklı şeyler. Protein barı besin açısından iyidir ama ultra işlenmiştir; zeytinyağı minimal işlenmiştir ama tek başına besin çeşitliliği vermez. Tek eksene bakan sistemler (Nutri-Score sadece besine, NOVA sadece işlemeye) bu ayrımı kaçırıyor. Ben ikisini birden görebilen bir skor istiyorum."),',
   "ozet iki eksen")

dg('p("Sistem uçtan uca çalışıyor. Ham veri indiriliyor, temizleniyor, model eğitiliyor, skor üretiliyor ve sonuçlar testlerle korunuyor. Tüm süreç komut satırından yeniden üretilebilir."),',
   'p("Sistem uçtan uca çalışıyor: ham veri iniyor, temizleniyor, model eğitiliyor, skor çıkıyor ve sonuçları testler koruyor. Hepsi komut satırından yeniden üretilebiliyor."),',
   "ozet sistem")

# ── Bulgu kutulari ───────────────────────────────────────────────────
dg('"Hedef değişken (NBS), modele girdi olarak verilen oranların ağırlıklı toplamıydı. Model besin profilinden kalite öğrenmiyor, formülü ezberliyordu. R-kare değerinin 0,999 çıkması bunun belirtisiydi.",\n    "Yeni mimaride model yalnızca NOVA tahmin ediyor; NBS formülden hesaplanıyor. Dairesellik yapısal olarak imkânsız.",',
   '"Hedef değişken (NBS), modele girdi olarak verdiğim oranların ağırlıklı toplamıydı. Yani model besin profilinden kalite öğrenmiyor, benim formülümü ezberliyordu. R-kare 0,999 çıkması da bunun belirtisiymiş.",\n    "Yeni kurulumda model sadece NOVA tahmin ediyor, NBS formülden hesaplanıyor. Aynı daire bir daha kurulamaz.",',
   "bulgu 1")

dg('"TÜBER, Türkiye ortalama diyetinin ölçülmüş protein kalitesini (DIAAS %83) dikkate alarak protein referansını yukarı çekiyor: erkek için 63,6 gram yerine 79,7 gram.",\n    "Buğday ağırlıklı diyet lizin aminoasidinde sınırlı olduğu için aynı protein miktarı günlük ihtiyacın daha küçük kısmını karşılıyor. ABD veya EFSA referansı kullanan hiçbir sistemde bu düzeltme yok.",',
   '"TÜBER, Türkiye ortalama diyetinin ölçülmüş protein kalitesini (DIAAS %83) dikkate alıp protein referansını yukarı çekiyor: erkek için 63,6 yerine 79,7 gram.",\n    "Sebebi şu: buğday ağırlıklı diyet lizin bakımından sınırlı, o yüzden aynı protein miktarı günlük ihtiyacın daha küçük kısmını karşılıyor. ABD ya da EFSA referansı kullanan hiçbir sistemde bu düzeltme yok. Kültürel uyarlama iddiamın somut karşılığı bu.",',
   "bulgu 2")

dg('"Başvuru formunda geçen “NOVA etiketlerinde %58 tutarsızlık” iddiası hiçbir ölçümle desteklenmedi. Kodda da izi bulunamadı.",\n    "Tanımsal çelişki oranı %0,90 (alt sınır), model-etiket ayrışması %10,64. Ayrışmaların %81,2’si NOVA 3–4 sınırında yoğunlaşıyor; bu, sınıflandırma sisteminin bilinen belirsizlik bölgesi.",',
   '"Formda yazan “NOVA etiketlerinde %58 tutarsızlık” iddiasını hiçbir ölçümle doğrulayamadım. Eski kodda da izi yok.",\n    "Ölçtüğüm değerler: tanımsal çelişki %0,90 (bu bir alt sınır), model-etiket ayrışması %10,64. Ayrışmaların %81,2’si zaten NOVA 3–4 sınırında, yani sınıflandırma sisteminin bilinen belirsizlik bölgesinde. Makalede %58’i tekrarlamamam lazım.",',
   "bulgu 3")

dg('"Skor hiçbir zaman bastırılmıyor. Model emin olduğunda tam sayı, emin olmadığında aralık veriyor — ve bu aralık matematiksel garanti taşıyor: gerçek işleme sınıfı, verilen kümenin içindedir (en az %90 olasılıkla).",\n    "Hedef %90, gerçekleşen %90,55. Ürünlerin %82,3’ü tam sayı alıyor. Hiçbir beslenme skorlama sisteminde (Nutri-Score, NOVA, FPro) hata payı kavramı yok; hepsi tek sayı verip belirsizliği hiç konuşmuyor.",',
   '"Skoru hiçbir zaman bastırmıyorum. Model eminse tam sayı, emin değilse aralık veriyorum — ve bu aralığın matematiksel garantisi var: gerçek işleme sınıfı verdiğim kümenin içinde, en az %90 ihtimalle.",\n    "Hedef %90’dı, %90,55 çıktı. Ürünlerin %82,3’ü tam sayı alıyor. Baktığım hiçbir beslenme skorunda (Nutri-Score, NOVA, FPro) hata payı kavramı yok, hepsi tek sayı verip belirsizliği hiç konuşmuyor.",',
   "bulgu 4")

# ── Bolum 2 giris ────────────────────────────────────────────────────
dg('p("Bu bölüm çalışmanın sırasını ve her adımda ne öğrenildiğini kaydeder. Sıra önemli: bazı kararlar ancak önceki adımın sonucu görüldüğünde verilebildi."),',
   'p("Burada işi hangi sırayla yaptığımı ve her adımda ne öğrendiğimi yazdım. Sıra önemli çünkü bazı kararları ancak önceki adımın sonucunu görünce verebildim."),',
   "b2 giris")

dg('p("Elimizde iki belge vardı: onaylanmış bir araştırma desteği başvurusu ve Şubat 2026’da sunulmuş bir kongre bildirisi. Kod ise ayrı bir arşivdeydi ve incelenmemişti."),',
   'p("Başlarken elimde iki belge vardı: onaylanmış BAP başvurusu ve Şubat 2026’da sunduğumuz kongre bildirisi. Kod ayrı bir arşivdeydi ve hiç incelememiştim."),',
   "b2 baslangic")

dg('p("Open Food Facts’in güncel dökümü indirildi ve bütünlüğü doğrulandı. İlk profil çıkarıldığında üç şey netleşti."),',
   'p("Open Food Facts’in güncel dökümünü indirip bütünlüğünü doğruladım. İlk profili çıkarınca üç şey netleşti."),',
   "b2 veri kesfi")

dg('p("Sekiz kaynak tarandı. Üç tanesi projenin yönünü doğrudan değiştirdi."),',
   'p("Sekiz kaynak taradım. Üçü projenin yönünü doğrudan değiştirdi."),',
   "b2 literatur")

dg('p("Önceki çalışmanın arşivi açıldı ve satır satır okundu. Dört yapısal sorun tespit edildi."),',
   'p("Önceki çalışmanın arşivini açıp satır satır okudum. Dört yapısal sorun buldum."),',
   "b2 eski kod")

dg('p("Eski çalışmanın fikirleri ayakta; yalnız uygulamaları değişti."),',
   'p("Eski çalışmanın fikirleri duruyor, sadece uygulamaları değişti. Bugünkü kod sıfırdan başlamadı."),',
   "b2 korunanlar")

# ── Bolum 3 ──────────────────────────────────────────────────────────
dg('p("Projedeki tek öğrenme görevi NOVA sınıflandırmasıdır. NBS tahmin edilmez; modelden gelen olasılıklarla formülden hesaplanır."),',
   'p("Projede tek bir öğrenme görevi var: NOVA sınıflandırma. NBS’yi tahmin ettirmiyorum, modelden gelen olasılıklarla formülden hesaplıyorum."),',
   "b3 ilke")

dg('"NBS bir formüldür. Besin değerleri ve işleme düzeyi biliniyorsa NBS kesin olarak bellidir; ortada tahmin edilecek bir belirsizlik yoktur, aritmetik vardır.",\n    "“Besin değerlerinden NBS tahmin ediyorum” demek, modele formülün girdilerini verip formülün çıktısını sormaktır. Model kaliteyi değil, formülü öğrenir.",\n    "NOVA ise insan tarafından atanmış bir etikettir, formülden türetilmemiştir. Öğrenilebilecek tek meşru hedef odur.",',
   '"NBS bir formül. Besin değerleri ve işleme düzeyi biliniyorsa NBS kesin olarak belli; ortada tahmin edilecek belirsizlik yok, aritmetik var.",\n    "“Besin değerlerinden NBS tahmin ediyorum” demek, modele formülün girdilerini verip formülün çıktısını sormak demek. Model kaliteyi değil formülü öğrenir. Eski kurulumda tam olarak bu olmuş.",\n    "NOVA ise insanın atadığı bir etiket, formülden türetilmiyor. Öğrenilebilecek tek meşru hedef o.",',
   "b3 neden")

dg('p("Menichetti ve arkadaşlarının (2023) FPro tanımından alındı. Kendi icadımız değil; atıfla kullanılıyor, kodu kopyalanmıyor (AGPL-3.0 lisanslı ve araştırma amaçlı)."),',
   'p("Bu bizim icadımız değil, Menichetti ve arkadaşlarının (2023) FPro tanımı. Atıf vererek kullanıyorum ama kodlarını kopyalamıyorum — AGPL-3.0 lisanslı ve araştırma amaçlı, ticari plana engel olur."),',
   "b3 Y ekseni")

dg('p("Ana ölçek yüz gram üzerinden hesaplanıyor. Zeytinyağı yüz gram tüketilmiyor; ana ölçekte X ortancası 34,5 çıkıyor ve savunulamaz bir sonuç doğuyor. PAHO bu bileşenleri modelden tamamen dışlıyor; biz dışlamak yerine kendi içinde karşılaştırıyoruz."),',
   'p("Ana ölçek 100 gram üzerinden hesaplanıyor ama zeytinyağı 100 gram tüketilmiyor. Ana ölçekte X ortancası 34,5 çıkıyordu, yani “zeytinyağı kötü” demiş oluyordum. Savunulamaz. PAHO bu bileşenleri modelden tamamen dışlıyor; ben dışlamak yerine kendi içinde karşılaştırmayı seçtim."),',
   "b3 mutfak")

dg('p("Dört alt tip incelendi. Yalnızca birinde bilimsel dayanağı olan bir kalite ekseni bulundu."),',
   'p("Dört alt tipe baktım. Sadece birinde bilimsel dayanağı olan bir kalite ekseni buldum."),',
   "b3 dort alt tip")

dg('"Şeker grubuna ince skor vermek uydurma olurdu. Dünya Sağlık Örgütü serbest şekerleri eşdeğer sayıyor ve veri de bunu destekliyor. Düz skor verildi ve nedeni hem kullanıcıya hem teste yazıldı.",',
   '"Şeker grubuna ince skor vermek uydurma olurdu. WHO zaten serbest şekerleri eşdeğer sayıyor ve veri de bunu destekliyor. Düz skor verip nedenini hem kullanıcıya hem teste yazdım.",',
   "b3 uydurma")

# ── Bolum 4 ──────────────────────────────────────────────────────────
dg('p("Üç kapı kuruldu. Üçü de yaşanmış bir hatadan doğdu ve o hata sınıfını yapısal olarak imkânsız kılıyor."),',
   'p("Üç kapı kurdum. Üçü de yaşanmış bir hatadan çıktı ve o hata sınıfını yapısal olarak imkânsız kılıyor."),',
   "b4 giris")

dg('p("Hedef NBS’den NOVA’ya geçince sızıntı riski de yer değiştirdi. Artık tehlike, NOVA’nın tanımını kodlayan alanlar."),',
   'p("Hedefi NBS’den NOVA’ya çevirince sızıntı riski de yer değiştirdi. Artık tehlike, NOVA’nın tanımını içeren alanlar."),',
   "b4 sizinti")

dg('p("Kayıtlı olmayan hiçbir kolon model matrisine giremez. Yeni bir özellik eklemek, kayıt defterine rolü ile birlikte satır eklemek demektir."),',
   'p("Kayıtlı olmayan hiçbir kolon model matrisine giremiyor. Yeni özellik eklemek, kayıt defterine rolüyle birlikte satır eklemek demek."),',
   "b4 kayit")

dg('p("Bu kapı bir sınıf hatayı kapatıyor: formüle giren ama filtrede olmayan besin. Yaşanmış hâli, biyolojik geçerlilik filtresinin sodyumu atlamasıydı."),',
   'p("Bu kapı bir sınıf hatayı kapatıyor: formüle giren ama filtrede olmayan besin. Yaşanmış hâli, biyolojik geçerlilik filtresinde sodyumu atlamış olmam."),',
   "b4 sozlesme")

# ── Bolum 5 ──────────────────────────────────────────────────────────
dg('p("Sağ taraftaki dört sütun sınıf bazında duyarlılık (recall) değerleridir. Sonuçlar test bölmesinde, 45.778 ürün üzerinde ölçülmüştür; model bu veriyi eğitim sırasında hiç görmemiştir."),',
   'p("Sağdaki dört sütun sınıf bazında duyarlılık. Sonuçlar test bölmesinde, 45.778 ürün üzerinde; model bu veriyi eğitimde hiç görmedi."),',
   "b5 recall")

dg('p("Birinci sıradaki özelliğin türetilmiş bir oran olması anlamlı: modelin öğrendiği şey tekil besin miktarları değil, besinler arası ilişki."),',
   'p("Birinci sıradakinin türetilmiş bir oran olması hoşuma gitti: model tekil besin miktarlarını değil, besinler arası ilişkiyi öğreniyor."),',
   "b5 ozellik")

dg('"NBS’nin NOVA grupları boyunca düşmesi ZAYIF bir geçerlilik kanıtıdır. Y ekseni zaten p1 ve p4’ten türüyor ve model NOVA’yı iyi tahmin ediyor; dolayısıyla düşüşün bir kısmı tanım gereği doğrudur.",\n    "Asıl yapı geçerliliği kanıtı X’in monotonluğudur: 70,9 > 60,4 > 56,6. X’i model hiç görmez; besin değerlerinden formülle hesaplanır. Bu sıralama, besin yoğunluğunun işleme düzeyiyle bağımsız olarak azaldığını gösterir.",',
   '"NBS’nin NOVA boyunca düşmesi ZAYIF bir kanıt, bunu makalede belirtmem lazım. Çünkü Y zaten p1 ve p4’ten türüyor ve model NOVA’yı iyi tahmin ediyor; yani düşüşün bir kısmı tanım gereği doğru çıkıyor.",\n    "Asıl kanıt X’in monotonluğu: 70,9 > 60,4 > 56,6. X’i model hiç görmüyor, besin değerlerinden formülle hesaplanıyor. Bu sıralama besin yoğunluğunun işleme düzeyinden bağımsız olarak azaldığını gösteriyor.",',
   "b5 uyari")

dg('p("Bu değer “orta” olarak nitelenmemelidir: sıralama varyansının yaklaşık %60’ı paylaşılmaktadır. Geri kalan %40 gerçekten yeni bilgidir. Bu çerçeve, “tamamen farklı bir şey ölçüyoruz” iddiasından daha savunulabilirdir."),',
   'p("Buna “orta korelasyon” demek cömertlik olur: sıralama varyansının yaklaşık %60’ını paylaşıyoruz. Kalan %40 gerçekten yeni bilgi. Bunu böyle yazmak, “tamamen farklı bir şey ölçüyoruz” demekten daha savunulabilir."),',
   "b5 yakinsak")

dg('p("Bu noktaya kadar tüm veri tek kaynaktan geliyordu. O kaynağın sistematik bir sapması varsa model onu öğrenmiş olur ve bunu bilmek gerekir. USDA FoodData Central ikinci bir göz olarak kullanıldı."),',
   'p("Buraya kadar bütün veri tek kaynaktan geliyordu. O kaynağın sistematik bir sapması varsa model onu öğrenmiş olur ve bunu bilmem gerekiyordu. USDA FoodData Central’ı ikinci göz olarak kullandım."),',
   "b5 usda giris")

dg('"Open Food Facts’in besin verileri, üretici beyanına dayanan USDA ile eşleştikleri yerde tutuyor. Modelin öğrendiği şey bir topluluk sapması değil.",\n    "Bu, tek kaynağa bağımlılık eleştirisine verilecek somut cevaptır.",',
   '"Open Food Facts’in besin verileri, üretici beyanına dayanan USDA ile eşleştikleri yerde tutuyor. Yani modelin öğrendiği şey bir topluluk sapması değil.",\n    "Tek kaynağa bağımlılık eleştirisi gelirse cevabım bu.",',
   "b5 usda kutu")

dg('p("İlk sürümde ortalama fark kullanılmıştı ve sonuç şuydu: sekiz besinden altısında “sistematik sapma var”. Bu yanlıştı."),',
   'p("İlk denememde ortalama fark kullandım ve sekiz besinden altısında “sistematik sapma var” sonucu çıktı. Yanlıştı."),',
   "b5 usda hata")

dg('"Uç değerlerin baskın olduğu bir dağılımda ortalama fark, sistematik sapmanın göstergesi değildir. Robust ölçüm (medyan) kullanılmalıdır.",\n    "Bu hata raporun ilk sürümünde vardı ve düzeltildi. Kod içinde de gerekçesiyle birlikte belgelenmiştir.",',
   '"Uç değerlerin baskın olduğu bir dağılımda ortalama fark, sistematik sapmanın göstergesi olmuyor. Medyan gibi robust bir ölçüm kullanmak lazım.",\n    "Bu hatayı raporun ilk sürümünde yaptım, sonra düzelttim. Kodun içine de gerekçesiyle yazdım ki bir daha aynı yere düşmeyeyim.",',
   "b5 ders")

# ── Bolum 6-7 ────────────────────────────────────────────────────────
dg('p("Raporun ilk sürümünde açık olan dört madde tamamlandı."),',
   'p("Raporun ilk sürümünde açık bıraktığım dört maddeyi tamamladım."),',
   "b6 kapananlar")

dg('p("Bunların hiçbiri yayınlanmış metinde değil; makale henüz yazılmadı. Makaleye taşınmamaları yeterli."),',
   'p("Bunların hiçbiri yayınlanmış metinde geçmiyor, makaleyi de henüz yazmadım. Makaleye taşımamam yeterli."),',
   "b6 duzeltmeler")

dg('p("Alanda iki aktif rakip var ve konumlandırmanın buna göre ayarlanması gerekiyor."),',
   'p("Alanda iki aktif rakip var, konumlandırmamı buna göre ayarlamam lazım."),',
   "b6 rekabet")

dg('"Doğrudan doğruluk yarışına girilmemelidir. Tez “daha doğru sınıflandırıyorum” değil, şu olmalı:",',
   '"Doğrudan doğruluk yarışına girmemeliyim; %67 ile %85’i yan yana koyarsam kaybederim. Tezim “daha doğru sınıflandırıyorum” değil şu olmalı:",',
   "b6 konumlandirma")

dg('p("Plan üç dalgaya ayrıldı. Her dalganın kendi çıktı tanımı ve kapısı var; kapı geçilmeden sonraki dalgaya başlanmaz."),',
   'p("Planı üç dalgaya ayırdım. Her dalganın kendi çıktısı ve kapısı var; kapıyı geçmeden sonrakine başlamayacağım."),',
   "b7 giris")

dg('p("Amaç: bugün açık olan uçları kapatmak ve sistemi yayına hazır hâle getirmek. Bu dalganın hiçbir maddesi yeni araştırma içermez; hepsi mevcut altyapının tamamlanmasıdır."),',
   'p("Amacım açık uçları kapatıp sistemi yayına hazır hâle getirmek. Bu dalgada yeni araştırma yok, hepsi mevcut altyapıyı tamamlama işi."),',
   "b7 dalga1")

dg('p("Amaç: literatürde boşluk olan üç alanda somut katkı üretmek ve makaleyi yazmak. Dalga I’in kapısı geçilmeden başlanmaz."),',
   'p("Amacım literatürde boşluk olan üç alanda somut katkı üretip makaleyi yazmak. Dalga I’in kapısını geçmeden başlamayacağım."),',
   "b7 dalga2")

# ── Surum ────────────────────────────────────────────────────────────
dg('text: "Sürüm 1.2  ·  4 Ağustos 2026"', 'text: "Sürüm 1.3  ·  4 Ağustos 2026"', "surum")
dg('text: "Depo: nbs-model  ·  18 commit  ·  64 test"',
   'text: "Depo: nbs-model  ·  19 commit  ·  64 test"', "commit sayisi")
dg("Bu belge nbs-model deposunun 4 Ağustos 2026 tarihli durumunu (commit 0de520f) yansıtır.",
   "Bu belge nbs-model deposunun 4 Ağustos 2026 tarihli durumunu (commit 79b3ed9) yansıtır.",
   "kapanis")

io.open(p, "w", encoding="utf-8").write(s)
print("\nbelge.js surum 1.3")
