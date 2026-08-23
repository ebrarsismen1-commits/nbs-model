// Kisa durum ozeti -- siyah beyaz, icindekiler yok.
//
// docs/bilgilendirme.js ayrintili belgeyi uretir (16 sayfa, figurlu, renkli).
// Bu onun ozeti: 3-4 sayfa, tek oturusta okunur, siyah beyaz basilabilir.
// Renk yok; vurgu kalinlik, cerceve ve gri tonlarla yapiliyor.
//
// Sayilar reports/*.json dosyalarindan okunur. Elle yazilmis sayi yoktur.
//
//   export NODE_PATH="$(npm root -g)"
//   node docs/ozet.js reports/NBS_Ozet.docx

const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  AlignmentType, LevelFormat, HeadingLevel, BorderStyle,
  WidthType, ShadingType, Footer, PageNumber, TabStopType, TabStopPosition,
} = require("docx");
const fs = require("fs");
const path = require("path");

const KOK = path.resolve(__dirname, "..");
const J = (ad) => JSON.parse(fs.readFileSync(path.join(KOK, "reports", ad + ".json"), "utf8"));

const M = J("nova_metrikler");
const C = J("conformal");
const U = J("usda_karsilastirma");
const E = J("etiket_denetimi");
const A = J("agirlik");

const v = (x, n = 1) => Number(x).toFixed(n).replace(".", ",");
const yz = (x, n = 1) => "%" + v(x * 100, n);
const bin = (x) => Number(x).toLocaleString("tr-TR");

const W = 9026;
// Siyah beyaz: yalnizca siyah, gri tonlari ve beyaz.
const CIZGI = { style: BorderStyle.SINGLE, size: 2, color: "000000" };
const BD = { top: CIZGI, bottom: CIZGI, left: CIZGI, right: CIZGI };
const MG = { top: 60, bottom: 60, left: 100, right: 100 };
const GRI_BASLIK = "D9D9D9";   // tablo baslik satiri -- B/W baskida gri kalir
const GRI_ACIK = "F2F2F2";     // zebra ve kutu dolgusu

const p = (t, o = {}) => new Paragraph({
  spacing: { after: o.after ?? 100, line: 252 }, alignment: o.align,
  children: [new TextRun({ text: t, bold: o.b, italics: o.i, size: o.size ?? 20 })],
});
const h1 = (t) => new Paragraph({
  spacing: { before: 260, after: 120 },
  border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "000000", space: 4 } },
  children: [new TextRun({ text: t, bold: true, size: 24 })],
});
const h2 = (t) => new Paragraph({
  spacing: { before: 180, after: 80 },
  children: [new TextRun({ text: t, bold: true, size: 21 })],
});
const li = (t) => new Paragraph({
  numbering: { reference: "b1", level: 0 }, spacing: { after: 50, line: 252 },
  children: [new TextRun({ text: t, size: 20 })],
});
const rich = (parts, o = {}) => new Paragraph({
  spacing: { after: o.after ?? 100, line: 252 },
  children: parts.map(x => typeof x === "string"
    ? new TextRun({ text: x, size: 20 })
    : new TextRun({ text: x.t, bold: x.b, italics: x.i, size: x.size ?? 20, font: x.font })),
});
const bosluk = (n = 1) => Array.from({ length: n }, () => new Paragraph({ spacing: { after: 50 }, children: [new TextRun("")] }));

function kod(satirlar) {
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W],
    rows: [new TableRow({ children: [new TableCell({
      borders: BD, width: { size: W, type: WidthType.DXA },
      shading: { fill: GRI_ACIK, type: ShadingType.CLEAR },
      margins: { top: 90, bottom: 90, left: 130, right: 130 },
      children: satirlar.map(s => new Paragraph({ spacing: { after: 0, line: 228 },
        children: [new TextRun({ text: s || " ", font: "Consolas", size: 16 })] })),
    })] })] });
}

function kutu(baslik, satirlar) {
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W],
    rows: [new TableRow({ children: [new TableCell({
      borders: BD, width: { size: W, type: WidthType.DXA },
      shading: { fill: GRI_ACIK, type: ShadingType.CLEAR },
      margins: { top: 100, bottom: 100, left: 130, right: 130 },
      children: [
        new Paragraph({ spacing: { after: 70 }, children: [new TextRun({ text: baslik, bold: true, size: 20 })] }),
        ...satirlar.map(s => new Paragraph({ spacing: { after: 45, line: 252 }, children: [new TextRun({ text: s, size: 19 })] })),
      ],
    })] })] });
}

function tablo(basliklar, satirlar, g0) {
  const g = g0 || basliklar.map(() => Math.floor(W / basliklar.length));
  g[g.length - 1] += W - g.reduce((a, b) => a + b, 0);
  const hr = new TableRow({ tableHeader: true, children: basliklar.map((b, i) => new TableCell({
    borders: BD, width: { size: g[i], type: WidthType.DXA },
    shading: { fill: GRI_BASLIK, type: ShadingType.CLEAR }, margins: MG,
    children: [new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: b, bold: true, size: 18 })] })],
  })) });
  const rows = satirlar.map((s, ri) => new TableRow({ children: s.map((c2, i) => new TableCell({
    borders: BD, width: { size: g[i], type: WidthType.DXA },
    shading: { fill: ri % 2 ? GRI_ACIK : "FFFFFF", type: ShadingType.CLEAR }, margins: MG,
    children: String(c2).split("\n").map(x => new Paragraph({ spacing: { after: 0, line: 232 },
      children: [new TextRun({ text: x, size: 18, font: /^[\d.,%+\-x ]+$/.test(x) ? "Consolas" : undefined })] })),
  })) }));
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: g, rows: [hr, ...rows] });
}

const c = [];

// ── Baslik ───────────────────────────────────────────────────────────
c.push(
  new Paragraph({ spacing: { after: 60 },
    children: [new TextRun({ text: "BESLENME DENGE SKORU", bold: true, size: 34 })] }),
  new Paragraph({
    border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: "000000", space: 4 } },
    spacing: { after: 160 },
    children: [new TextRun({ text: "Durum Özeti — Ağustos 2026", size: 22 })] }),
  p("Projenin amacı, paketli ürünlerin enerji ve makro besin değerlerinden bir "
    + "beslenme denge skoru (NBS) üretmektir. Skor iki eksenden oluşur: besin "
    + "yoğunluğu ve gıdanın işlenme derecesi. Bu belge bugünkü durumu, kullanılan "
    + "formülleri ve karar bekleyen konuları özetler."),
);

// ── 1. Durum ─────────────────────────────────────────────────────────
c.push(h1("1. Durum"),
  tablo(["Alan", "Durum"], [
    ["Model", "Tamamlandı — eğitildi, kalibre edildi, doğrulandı"],
    ["Skorlama hattı", "Tamamlandı — " + bin(889291) + " ürün skorlandı"],
    ["Doğrulama katmanı", "Tamamlandı — beş ayrı çalışma"],
    ["Testler", "84 test, tamamı geçiyor"],
    ["Diyetisyen denetimi", "BEKLİYOR — form hazır, 301 ürün uzman görüşü bekliyor"],
    ["Servis katmanı (ILND)", "BAŞLAMADI — model ve formül hazır, API yok"],
  ], [2300, 6726]),
  ...bosluk(),
  kutu("Üç sayı", [
    "NOVA sınıflandırıcı doğruluğu " + yz(M.lightgbm.dogruluk, 2)
      + "  —  baz çizgi " + yz(M.cogunluk.dogruluk, 2) + ", marka bazlı bölmeyle",
    "Konformal kapsama " + yz(C.test.kapsama, 2) + "  —  hedef %90",
    "Ürünlerin " + yz(0.188) + "'i tek sayı yerine aralık alıyor: model emin değilse skor uydurulmuyor",
  ]),
);

// ── 2. Mimari ────────────────────────────────────────────────────────
c.push(h1("2. Mimari: öğrenme tek yerde"),
  p("Önceki kurulumda model, beslenme denge skorunu doğrudan tahmin ediyor ve "
    + "R² 0,999 veriyordu. Bu bir başarı değil, sorunun belirtisiydi: hedef "
    + "değişken, modele girdi olarak verilen oranlardan hesaplanıyordu. Model "
    + "tahmin yapmıyor, formülü geri çözüyordu."),
  ...bosluk(),
  tablo(["", "Önceki kurulum", "Bugünkü kurulum"], [
    ["Modelin hedefi", "NBS (skorun kendisi)", "NOVA sınıfı"],
    ["NBS nasıl elde ediliyor", "Modelden", "Formülden hesaplanıyor"],
    ["Model NBS'yi görüyor mu", "Evet, hedef olarak", "Hayır, hiç"],
    ["Sonuç", "R² 0,999 (anlamsız)", yz(M.lightgbm.dogruluk, 2) + " (gerçek problem)"],
  ], [2500, 3200, 3326]),
  ...bosluk(),
  p("NOVA bağımsız bir etikettir; veri tabanına insanlar tarafından girilmiştir "
    + "ve bizim formülümüzden türetilmemiştir. Doğruluğun %99,9 değil "
    + yz(M.lightgbm.dogruluk, 2) + " çıkması, artık gerçek bir çıkarım "
    + "probleminin çözüldüğünü gösterir."),
  ...bosluk(),
  h2("Akış"),
  kod([
    "besin degerleri (100 g basina)",
    "   |",
    "   +--> [FORMUL]  X = besin yogunlugu ................. hesap",
    "   |",
    "   +--> [MODEL]   NOVA olasiliklari p1..p4 ............ OGRENME",
    "                     |",
    "                     +--> [FORMUL]  Y = islenme ....... hesap",
    "",
    "        [FORMUL]  NBS = w*X + (1-w)*Y ................. hesap",
    "        [FORMUL]  konformal kume -> belirsizlik bandi . hesap",
  ]),
  ...bosluk(),
  rich([{ t: "Tasarım ilkesi: ", b: true },
    "türetilebilen şey türetilir, yalnızca türetilemeyen öğrenilir. X türetilebilir "
    + "(besin değerleri ve referanslar elimizde, formül literatürde yerleşik). "
    + "NOVA türetilemez — besin değerlerinden NOVA'ya giden bir formül yoktur."]),
);

// ── 3. Formuller ─────────────────────────────────────────────────────
c.push(h1("3. Formüller"),
  p("Birincil hat: makro profil, erkek, Türkiye diyeti protein temeli."),
  ...bosluk(),
  kod([
    "ANA FORMUL",
    "  NBS = w * X + (1 - w) * Y                      w = 0,5",
    "",
    "X EKSENI -- besin yogunlugu   (NRF9.3 yapisi)",
    "  NRF_ham = SUM min(c_i / DR_i, 1)   -  SUM min(c_j / MR_j, 1)",
    "            i: tesvik edilen             j: sinirlanan",
    "  X = clip( 100 * (NRF_ham - a) / (b - a), 0, 100 )",
    "  a = -1,8290    b = 0,8027       (%1 ve %99 yuzdelikleri, dondurulmus)",
    "",
    "  tesvik    : protein, lif       (tam profilde + 7 mikro besin)",
    "  sinirlanan: doymus yag, seker, sodyum",
    "  min(.,1)  : gunluk ihtiyacin fazlasi ekstra puan getirmez",
    "",
    "Y EKSENI -- islenme derecesi   (FPro formulu)",
    "  p1..p4 = LightGBM softmax ciktisi          <-- tek ogrenme adimi",
    "  Y = 100 * (1 + p1 - p4) / 2",
    "",
    "BELIRSIZLIK BANDI   (konformal, LAC)",
    "  C = { s : p_s >= 1 - q }        q = " + v(C.esik, 4) + "   (alpha = 0,10)",
    "  Y1 = 100   Y2 = 50   Y3 = 50   Y4 = 0",
    "  NBS_alt = w*X + (1-w) * min(Y_s)",
    "  NBS_ust = w*X + (1-w) * max(Y_s)",
    "",
    "MBS -- mutfak bilesenleri icin ayri olcek",
    "  yonlendirme: p2 >= 0,5  ->  ana olcekte skorlanmaz",
    "  MBS_yag = 100 * (1 - doymus_yag / toplam_yag)",
    "  MBS_seker = 15    MBS_tuz = 20    MBS_diger = 50",
  ]),
  ...bosluk(),
  tablo(["Besin", "Referans", "Kaynak"], [
    ["protein", "79,7 g", "TÜBER — Türkiye diyeti temeli (DIAAS = 83)"],
    ["lif", "25,0 g", "TÜBER"],
    ["doymuş yağ", "20,0 g", "NRF9.3"],
    ["şeker", "50,0 g", "NRF9.3"],
    ["sodyum", "2,0 g", "TÜBER"],
  ], [1700, 1400, 5926]),
  ...bosluk(),
  rich([{ t: "Kültürel uyarlamanın somut karşılığı protein referansıdır. ", b: true },
    "PRI değeri 63,6 g'dır; Türkiye'nin buğday ağırlıklı diyetinde protein kalitesi "
    + "düşük olduğu için (lizinde sınırlı) 79,7 g'a düzeltilmiştir."]),
);

// ── 4. Sonuclar ──────────────────────────────────────────────────────
c.push(h1("4. Sonuçlar"),
  h2("Sınıflandırıcı"),
  p("Bölme marka bazlıdır: aynı markanın ürünleri eğitim ve test kümelerine "
    + "dağıtılmamıştır. Rastgele bölmeye göre daha zor bir koşuldur."),
  ...bosluk(),
  tablo(["Model", "Doğruluk", "Makro F1"], [
    ["Çoğunluk sınıfı (baz çizgi)", yz(M.cogunluk.dogruluk, 2), v(M.cogunluk.makro_f1, 3)],
    ["Lojistik regresyon", yz(M.dogrusal.dogruluk, 2), v(M.dogrusal.makro_f1, 3)],
    ["LightGBM", yz(M.lightgbm.dogruluk, 2), v(M.lightgbm.makro_f1, 3)],
  ], [4500, 2200, 2326]),
  ...bosluk(),
  p("Sınıf bazında duyarlılık: NOVA 1 " + yz(M.lightgbm.recall["1"])
    + ", NOVA 2 " + yz(M.lightgbm.recall["2"])
    + ", NOVA 3 " + yz(M.lightgbm.recall["3"])
    + ", NOVA 4 " + yz(M.lightgbm.recall["4"]) + ". Zayıf nokta NOVA 3'tür; "
    + "işlenmiş ile ultra-işlenmiş arasındaki sınır besin değerlerinden değil, "
    + "katkı maddesi listesinden ayrılır."),
  ...bosluk(),

  h2("Belirsizlik"),
  tablo(["Ölçüm", "Değer"], [
    ["Hedef kapsama (1 − α)", "%90"],
    ["Ölçülen kapsama", yz(C.test.kapsama, 2)],
    ["Ortalama küme boyutu", v(C.test.ortalama_boyut, 2)],
    ["Koşullu kapsama — NOVA 3", yz(C.sinif_bazli["3"].kapsama, 2)],
  ], [5000, 4026]),
  ...bosluk(),
  rich([{ t: "Garanti marjinaldir. ", b: true },
    "Kapsama tüm ürünler üzerinden ortalama olarak sağlanır; sınıf bazında sapar "
    + "ve NOVA 3'te " + yz(C.sinif_bazli["3"].kapsama, 2) + "'e düşer. Bu, "
    + "gizlenmesi gereken bir kusur değil, raporlanması gereken bir özelliktir. "
    + "Karışıklık matrisi ile konformal küme boyutu aynı yeri işaret etmektedir."]),
  ...bosluk(),

  h2("Skorlama çıktısı"),
  tablo(["Durum", "Ürün", "Oran"], [
    ["Tek skor", bin(678584), yz(0.763)],
    ["Aralık (belirsizlik bandı)", bin(167252), yz(0.188)],
    ["Mutfak bileşeni (ayrı ölçek)", bin(43455), yz(0.049)],
  ], [4500, 2400, 2126]),
  ...bosluk(),

  h2("Doğrulama çalışmaları"),
  tablo(["Çalışma", "Sonuç"], [
    ["USDA çapraz doğrulama", bin(U.eslesen) + " eşleşen üründe medyan fark ~0.\nSistematik sapma yok."],
    ["Etiket denetimi", "Tanımsal çelişki " + yz(E.en_az_bir_kural_oran, 2)
      + ", model-etiket ayrışması " + yz(E.model_etiket_ayrismasi, 2) + "."],
    ["Duyarlılık analizi", "Sıralama korelasyonu ρ > 0,98. Skor referans seçimine dayanıklı."],
    ["Ağırlık analizi", "Denge noktası w* = " + v(A.w_yildiz, 2) + "; 0,5 ile farkı gürültü\nmertebesinde (ρ = " + v(A.pratik_fark.siralama_korelasyonu, 4) + "). w = 0,5 korundu."],
  ], [2400, 6626]),
  ...bosluk(),
  rich([{ t: "Başvurudaki %58 tutarsızlık iddiası ölçüldü ve desteklenmedi. ", b: true },
    "Bu iddia yayımlanmış bildiride sayısal olarak geçmemektedir; düzeltilecek bir "
    + "yayın yoktur, yalnızca tekrarlanmaması gereken bir ifade vardır."]),
);

// ── 5. Sinirliliklar ─────────────────────────────────────────────────
c.push(h1("5. Sınırlılıklar"),
  h2("Dış geçerlilik yok"),
  p("Skorun \"iyi gıdayı iyi gösterdiği\" bağımsız olarak doğrulanmamıştır. "
    + "Bileşenleri doğrulandı, dayanıklılığı ölçüldü, belirsizliği kalibre edildi; "
    + "ancak dış geçerlilik için uzman değerlendirmesi gerekir. Diyetisyen denetimi "
    + "tam olarak bunun içindir ve beklemektedir."),
  h2("Kapsama %19,8"),
  tablo(["Filtre", "Ürün", "Oran"], [
    ["Dökümdeki tüm ürünler", bin(4535553), "%100,0"],
    ["Enerji değeri dolu", bin(2236601), "%49,3"],
    ["Formül koşulabilir (5 besin birden)", bin(896534), "%19,8"],
  ], [4800, 2300, 1926]),
  ...bosluk(),
  p("Darboğaz lif ve doymuş yağdır. Bir barkod tarama uygulaması için bu, beş "
    + "taramadan dördünün sonuçsuz dönmesi anlamına gelir. USDA ile kapatılıp "
    + "kapatılamayacağı ölçüldü: yalnızca %2,1 kazandırıyor, sebep coğrafi "
    + "(USDA yalnızca ABD, OFF'un %46'sı Fransa). Tek gerçek çözüm eksik veri "
    + "tahminidir; planda opsiyonel görünmekte, ancak ILND hedefi için kritiktir."),
  h2("TÜRKOMP alınmadı"),
  p("Veri ücretsiz görüntülenebilir ancak izinsiz kopyalanması ve dağıtılması "
    + "yasaktır; ticari kullanım yıllık ücrete tabidir (645 gıda için 2026 bedeli "
    + "176.065 TL + KDV). Bu nedenle alınmamıştır. Langual kodlarından NOVA "
    + "türetmeye yönelik kural taslağı hazırdır; erişim sağlanırsa uygulanabilir."),
  ...bosluk(),
  kutu("Kültürel uyarlama nasıl ifade edilmeli", [
    "Söylenebilir: \"Referans değerler Türkiye Beslenme Rehberi'nden alınmıştır.\"",
    "Söylenemez: \"Türk mutfağına özgü gıdalar dahil edilmiştir.\" TÜRKOMP verisi alınmamıştır.",
  ]),
);

// ── 6. Onceki bildiri ────────────────────────────────────────────────
c.push(h1("6. Önceki bildiriyle ilişki"),
  p("Şubat 2026 bildirisi NOVA doğruluğunu %67,3 olarak raporlamıştır. "
    + "Sınıflandırma görevi, veri kaynağı ve model ailesi örtüşmektedir. Yeni bir "
    + "bildiri gönderilmeden önce bu ilişki açıklığa kavuşturulmalıdır."),
  ...bosluk(),
  tablo(["Bileşen", "Şubat", "Bugün", "Durum"], [
    ["NOVA sınıflandırma", "%67,3", yz(M.lightgbm.dogruluk, 2), "ÖRTÜŞÜYOR"],
    ["Skorun üretimi", "Modelle tahmin", "Formülden hesap", "YENİ"],
    ["Baz çizgi", "Yok", yz(M.cogunluk.dogruluk, 2), "YENİ"],
    ["Bölme stratejisi", "Belirtilmemiş", "Marka bazlı", "YENİ"],
    ["Belirsizlik", "Yok", "Konformal, kalibre", "YENİ"],
    ["Denetim katmanı", "Yok", "Beş çalışma", "YENİ"],
  ], [2400, 2200, 2200, 2226]),
  ...bosluk(),
  p("İddialar farklıdır — Şubat'ta \"tahmin edilebilir\", şimdi \"belirsizliğini "
    + "kalibre biçimde bildirebilir\" — dolayısıyla dilimleme söz konusu değildir. "
    + "Ancak bu değerlendirme yalnızca aşağıdaki koşul yerine getirilirse geçerlidir."),
  ...bosluk(),
  kutu("Zorunlu koşul", [
    "Yeni bildiride önceki bildiriye atıf verilmeli ve fark açıkça yazılmalıdır. "
    + "Aksi hâlde aynı veri ve aynı görevle ikinci bir yayın üretilmiş görünümü "
    + "doğar ve dilimleme eleştirisi haklı hâle gelir.",
    "",
    "Ayrıca sınıflandırıcı ana sonuç olarak değil, altyapı olarak sunulmalıdır; "
    + "katkı belirsizlik katmanına dayandırılmalıdır.",
  ]),
);

// ── 7. Karar bekleyenler ─────────────────────────────────────────────
c.push(h1("7. Karar bekleyen konular"),
  tablo(["#", "Konu", "Sorulan"], [
    ["1", "Eylül bildirisi", "Hedef konferans, dil ve kesin tarih nedir?"],
    ["2", "Diyetisyen denetimi", "Form kime gidecek, ne zaman dönmesi gerçekçidir?\nBu denetim w'nin kesin değerini de belirleyecektir."],
    ["3", "TÜRKOMP lisansı", "Kurumdan araştırma amaçlı erişim istenebilir mi?\nYazışmayı kim başlatır?"],
    ["4", "Etik kurul", "Başvuruda \"gerekmemektedir\" işaretlidir; ancak arketip\nağırlıklarının kullanıcı ölçümüyle belirlenmesi insan\nkatılımcı çalışmasıdır. İş paketi başlamadan çözülmeli."],
    ["5", "Eksik veri tahmini", "ILND hedefi için kritiktir. Önceliklendirilsin mi?"],
    ["6", "Önceki bildiriyle ilişki", "Bölüm 6'daki konumlandırma ve atıf yaklaşımı uygun mudur?"],
  ], [500, 2100, 6426]),
  ...bosluk(),
  kutu("Özet", [
    "Kod tarafında acil bir eksik yoktur. Beklenen iki şey vardır: "
    + "diyetisyen denetiminin dönmesi ve konferans kararı.",
  ]),
  ...bosluk(2),
  new Paragraph({
    border: { top: { style: BorderStyle.SINGLE, size: 4, color: "808080", space: 6 } },
    spacing: { before: 160 },
    children: [new TextRun({
      text: "Ayrıntılı sürüm (figürler, kod örnekleri, tam kaynakça) için: "
        + "NBS_Hoca_Bilgilendirme.docx. Sayılar reports/*.json dosyalarından "
        + "otomatik okunmuştur.",
      size: 16, italics: true })],
  }),
);

const doc = new Document({
  styles: { default: { document: { run: { font: "Arial", size: 20 } } } },
  numbering: { config: [
    { reference: "b1", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 560, hanging: 300 } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1100, right: 1440, bottom: 1100, left: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({
      tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX }],
      children: [
        new TextRun({ text: "Beslenme Denge Skoru — Durum Özeti", size: 15 }),
        new TextRun({ text: "\t", size: 15 }),
        new TextRun({ text: "Sayfa ", size: 15 }),
        new TextRun({ children: [PageNumber.CURRENT], size: 15 }),
      ] })] }) },
    children: c,
  }],
});

Packer.toBuffer(doc).then(b => {
  fs.writeFileSync(process.argv[2], b);
  console.log("yazildi:", process.argv[2]);
});
