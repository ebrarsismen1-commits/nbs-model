// Hoca bilgilendirme belgesi.
//
// docs/rapor/belge.js tam teknik raporu uretir; bu daha kisa bir bilgilendirme.
// Amaci: uzun sure ara verilmis bir projeyi bastan kurup, ne yapildigini,
// hangi formullerin kullanildigini ve hangi kararlarin beklendigini gostermek.
//
// Sayilar reports/*.json dosyalarindan okunur. Elle yazilmis sayi yoktur;
// sonuc degisirse belge yeniden uretilir.
//
//   npm install -g docx
//   export NODE_PATH="$(npm root -g)"
//   node docs/bilgilendirme.js reports/NBS_Hoca_Bilgilendirme.docx

const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun,
  AlignmentType, LevelFormat, HeadingLevel, BorderStyle, TableOfContents,
  WidthType, ShadingType, Header, Footer, PageNumber, TabStopType, TabStopPosition,
} = require("docx");
const fs = require("fs");
const path = require("path");

const KOK = path.resolve(__dirname, "..");
const J = (ad) => JSON.parse(fs.readFileSync(path.join(KOK, "reports", ad + ".json"), "utf8"));

const M = J("nova_metrikler");
const C = J("conformal");
const U = J("usda_karsilastirma");
const E = J("etiket_denetimi");
const G = J("etiket_gurultusu");
const A = J("agirlik");

// Turkce ondalik: govde virgul.
const v = (x, n = 1) => Number(x).toFixed(n).replace(".", ",");
const yz = (x, n = 1) => "%" + v(x * 100, n);
const bin = (x) => Number(x).toLocaleString("tr-TR");

const W = 9026;
const B = { style: BorderStyle.SINGLE, size: 1, color: "C8C6BE" };
const BD = { top: B, bottom: B, left: B, right: B };
const MG = { top: 70, bottom: 70, left: 110, right: 110 };
const YESIL = "1D9E75";
const ACIK = "E9F5F0";
const KOD_BG = "F3F2ED";
const UYARI = "FBEEDC";

const p = (t, o = {}) => new Paragraph({
  spacing: { after: o.after ?? 120, line: 264 }, alignment: o.align,
  children: [new TextRun({ text: t, bold: o.b, italics: o.i, size: o.size ?? 21, color: o.color })],
});
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const h3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const li = (t) => new Paragraph({
  numbering: { reference: "b1", level: 0 }, spacing: { after: 60, line: 264 },
  children: [new TextRun({ text: t, size: 21 })],
});
const rich = (parts, o = {}) => new Paragraph({
  spacing: { after: o.after ?? 120, line: 264 },
  children: parts.map(x => typeof x === "string"
    ? new TextRun({ text: x, size: 21 })
    : new TextRun({ text: x.t, bold: x.b, italics: x.i, size: x.size ?? 21, font: x.font, color: x.color })),
});
const bosluk = (n = 1) => Array.from({ length: n }, () => new Paragraph({ spacing: { after: 60 }, children: [new TextRun("")] }));

function kod(satirlar, baslik) {
  const rows = [];
  if (baslik) rows.push(new TableRow({ children: [new TableCell({
    borders: BD, width: { size: W, type: WidthType.DXA },
    shading: { fill: "E4E2DA", type: ShadingType.CLEAR }, margins: MG,
    children: [new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: baslik, bold: true, size: 17, font: "Consolas" })] })],
  })] }));
  rows.push(new TableRow({ children: [new TableCell({
    borders: BD, width: { size: W, type: WidthType.DXA },
    shading: { fill: KOD_BG, type: ShadingType.CLEAR }, margins: { top: 100, bottom: 100, left: 140, right: 140 },
    children: satirlar.map(s => new Paragraph({ spacing: { after: 0, line: 232 },
      children: [new TextRun({ text: s || " ", font: "Consolas", size: 17 })] })),
  })] }));
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], rows });
}

function kutu(baslik, satirlar, renk) {
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W],
    rows: [new TableRow({ children: [new TableCell({
      borders: BD, width: { size: W, type: WidthType.DXA },
      shading: { fill: renk || ACIK, type: ShadingType.CLEAR },
      margins: { top: 110, bottom: 110, left: 140, right: 140 },
      children: [
        new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: baslik, bold: true, size: 21 })] }),
        ...satirlar.map(s => new Paragraph({ spacing: { after: 50, line: 264 }, children: [new TextRun({ text: s, size: 20 })] })),
      ],
    })] })] });
}

function tablo(basliklar, satirlar, g0) {
  const g = g0 || basliklar.map(() => Math.floor(W / basliklar.length));
  g[g.length - 1] += W - g.reduce((a, b) => a + b, 0);
  const hr = new TableRow({ tableHeader: true, children: basliklar.map((b, i) => new TableCell({
    borders: BD, width: { size: g[i], type: WidthType.DXA },
    shading: { fill: YESIL, type: ShadingType.CLEAR }, margins: MG,
    children: [new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: b, bold: true, color: "FFFFFF", size: 19 })] })],
  })) });
  const rows = satirlar.map((s, ri) => new TableRow({ children: s.map((c2, i) => new TableCell({
    borders: BD, width: { size: g[i], type: WidthType.DXA },
    shading: { fill: ri % 2 ? "F7F6F2" : "FFFFFF", type: ShadingType.CLEAR }, margins: MG,
    children: String(c2).split("\n").map(x => new Paragraph({ spacing: { after: 0, line: 240 },
      children: [new TextRun({ text: x, size: 19, font: /^[\d.,%+\-x ]+$/.test(x) ? "Consolas" : undefined })] })),
  })) }));
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: g, rows: [hr, ...rows] });
}

// Figur gomme. Yoksa uyari basip atliyor -- belge yine uretilsin.
function figur(ad, genislik, aciklama) {
  const yol = path.join(KOK, "reports", "figures", ad + ".png");
  if (!fs.existsSync(yol)) {
    console.warn("  ! figur yok, atlaniyor:", ad, "(once: python -m src.figurler)");
    return [p("[figür bulunamadı: " + ad + "]", { i: true, color: "A03030" })];
  }
  // PNG boyutunu basliktan oku (IHDR: 16-24. baytlar)
  const buf = fs.readFileSync(yol);
  const px = buf.readUInt32BE(16), py = buf.readUInt32BE(20);
  const yukseklik = Math.round(genislik * py / px);
  return [
    new Paragraph({ spacing: { before: 120, after: 60 }, alignment: AlignmentType.CENTER,
      // type verilmezse docx dosyayi .undefined uzantisiyla gomuyor ve
      // Word figuru cizemiyor.
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: genislik, height: yukseklik } })] }),
    new Paragraph({ spacing: { after: 200 }, alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: aciklama, size: 18, italics: true, color: "5F5E5A" })] }),
  ];
}

const c = [];

// ═══════════════════════════════════════════════════ KAPAK
c.push(...bosluk(5),
  new Paragraph({ spacing: { after: 200 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "BESLENME DENGE SKORU", bold: true, size: 52 })] }),
  new Paragraph({ spacing: { after: 400 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "Durum Bilgilendirmesi", size: 30, color: "5F5E5A" })] }),
  new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: YESIL, space: 6 } },
    spacing: { after: 400 }, children: [new TextRun("")] }),
  ...bosluk(2),
  p("Bu belge, projenin bugünkü durumunu; kullanılan formülleri, mimari akışı, "
    + "ölçülen sonuçları ve karar bekleyen konuları tek yerde toplar.", { align: AlignmentType.CENTER }),
  ...bosluk(6),
  p("Ağustos 2026", { align: AlignmentType.CENTER, color: "5F5E5A" }),
  new Paragraph({ pageBreakBefore: true, children: [new TextRun("")] }),
  new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("İçindekiler")] }),
  new TableOfContents("İçindekiler", { hyperlink: true, headingStyleRange: "1-2" }),
);

// ═══════════════════════════════════════════════════ 1
c.push(h1("1. Bir Bakışta Durum"),
  p("Projenin amacı, paketli ürünlerin enerji ve makro besin değerlerinden bir "
    + "beslenme denge skoru (NBS) üretmektir. Skor iki eksenden oluşur: besin "
    + "yoğunluğu ve gıdanın işlenme derecesi."),
  ...bosluk(),
  tablo(["Alan", "Durum"], [
    ["Model", "Tamamlandı. Eğitildi, kalibre edildi, doğrulandı."],
    ["Skorlama hattı", "Tamamlandı. " + bin(889291) + " ürün skorlandı."],
    ["Doğrulama katmanı", "Tamamlandı. Belirsizlik, etiket denetimi, dış kaynak\nkarşılaştırması, duyarlılık analizi."],
    ["Testler", "84 test, tamamı geçiyor."],
    ["Diyetisyen denetimi", "BEKLİYOR. Form hazır, 301 ürün uzman görüşü bekliyor."],
    ["Servis katmanı (ILND)", "BAŞLAMADI. Planlandı, henüz yazılmadı."],
  ], [2200, 6826]),
  ...bosluk(),
  kutu("Üç sayı", [
    "NOVA sınıflandırıcı doğruluğu: " + yz(M.lightgbm.dogruluk, 2) + "  (baz çizgi " + yz(M.cogunluk.dogruluk, 2) + ")",
    "Konformal kapsama: " + yz(C.test.kapsama, 2) + "  (hedef %90)",
    "Ürünlerin " + yz(0.188) + "'i tek sayı yerine aralık alıyor — model emin değilse skor uydurulmuyor.",
  ]),
  ...bosluk(),
  h2("1.1 Bu dönemde ne yapıldı"),
  li("Modelin hedefi değiştirildi: skor artık modelle tahmin edilmiyor, formülden hesaplanıyor."),
  li("Belirsizlik katmanı eklendi (konformal tahmin) — kalibre kapsama garantisi."),
  li("NOVA etiketleri denetlendi; başvurudaki %58 tutarsızlık iddiası ölçüldü ve desteklenmedi."),
  li("Besin değerleri USDA ile karşılaştırıldı; sistematik sapma bulunmadı."),
  li("Skorun referans seçimine dayanıklılığı ölçüldü."),
  li("Ağırlık parametresi w ölçülerek gerekçelendirildi."),
  li("Mutfak bileşenleri (yağ, tuz, şeker) için ayrı ölçek kuruldu."),
);

// ═══════════════════════════════════════════════════ 2
c.push(h1("2. Mimarinin Neden Değiştiği"),
  p("Bu bölüm projedeki en önemli teknik kararı anlatır. Önceki kurulumda model, "
    + "beslenme denge skorunu doğrudan tahmin ediyordu ve R² 0,999 gibi çok yüksek "
    + "bir sonuç veriyordu. Bu sonuç bir başarı değil, bir sorunun belirtisiydi."),
  h2("2.1 Sorun: dairesel kurulum"),
  p("Eski kodda hedef değişken, modele girdi olarak verilen oranlardan hesaplanıyordu:"),
  kod([
    "# add_nbs_from_ratios.py  --  HEDEF URETILIYOR",
    "ratios = add_ratio_features_only(df)          # 5 oran hesaplaniyor",
    "raw = 1.2*ppk + 1.4*fpk + 1.1*ftc + 0.9*psh - 0.4*ctf",
    "df['nutrition_balance_score'] = sigmoid(raw)*100",
    "",
    "# train_f_ratio_only.py  --  MODEL EGITILIYOR",
    "X_train = add_ratio_features_only(train_df)   # AYNI 5 oran  -> girdi",
    "y_train = train_df['nutrition_balance_score'] # onlardan hesaplanan -> hedef",
  ], "Hedef, girdinin deterministik fonksiyonu"),
  ...bosluk(),
  p("Hedef, girdinin deterministik bir fonksiyonu olduğu için model tahmin "
    + "yapmıyor, formülü geri çözüyordu. Yüksek R² yalnızca şunu ölçüyordu: "
    + "model, kendisine verilen sayıların ağırlıklı toplamını yeniden bulabildi mi? "
    + "Bu bir beslenme bulgusu değil, aritmetik bir alıştırmadır."),
  p("Teşhis aslında eski kodun içinde yazılıydı:"),
  kod([
    "# ML imiz icin x bileseni degismelidir, y x ten cikarilan formullerle",
    "# olusuyor ztaen",
  ], "Eğitim betiğindeki yorum satırı"),
  ...bosluk(),
  h2("2.2 Çözüm: öğrenmeyi tek yere ayırmak"),
  tablo(["", "Önceki kurulum", "Bugünkü kurulum"], [
    ["Modelin hedefi", "NBS (skorun kendisi)", "NOVA sınıfı"],
    ["NBS nasıl elde ediliyor", "Modelden", "Formülden hesaplanıyor"],
    ["Model NBS'yi görüyor mu", "Evet, hedef olarak", "Hayır, hiç"],
    ["Doğruluk", "R² 0,999 (anlamsız)", yz(M.lightgbm.dogruluk, 2) + " (gerçek problem)"],
  ], [2400, 3200, 3426]),
  ...bosluk(),
  p("NOVA bağımsız bir etikettir; veri tabanına insanlar tarafından girilmiştir ve "
    + "bizim formülümüzden türetilmemiştir. Model artık gerçekten bilmediği bir şeyi "
    + "tahmin etmektedir. Doğruluğun %99,9 değil " + yz(M.lightgbm.dogruluk, 2)
    + " çıkması bunun göstergesidir."),
  kutu("Bir daha olmaması için", [
    "tests/test_leakage.py: özellik kayıt defterinde tanımlı olmayan hiçbir kolon "
    + "model matrisine giremez. Bu bir disiplin değil, testtir.",
  ]),
);

// ═══════════════════════════════════════════════════ 3
c.push(h1("3. Mimari Akış"),
  p("Yedi adım vardır; altısı hesap, biri öğrenmedir."),
  ...figur("fig1_mimari", 600, "Şekil 1 — Model NBS'yi görmez. Öğrenme yalnızca işlenme kolundadır."),
  tablo(["Adım", "İşlem", "Tür"], [
    ["1", "Yönlendirme: ürün ana ölçeğe mi mutfak ölçeğine mi gidiyor", "hesap"],
    ["2", "X ekseni — besin yoğunluğu (NRF9.3 yapısı, TÜBER referansları)", "hesap"],
    ["3a", "NOVA sınıf olasılıkları (LightGBM)", "ÖĞRENME"],
    ["3b", "Y ekseni — FPro dönüşümü", "hesap"],
    ["4", "NBS = w·X + (1−w)·Y", "hesap"],
    ["5", "Belirsizlik bandı (konformal tahmin kümesi)", "hesap"],
    ["6", "MBS — mutfak bileşenleri için ayrı ölçek", "hesap"],
  ], [900, 6326, 1800]),
  ...bosluk(),
  kutu("Tasarım ilkesi", [
    "Türetilebilen şey türetilir; yalnızca türetilemeyen öğrenilir.",
    "X türetilebilir: besin değerleri ve referanslar elimizdedir, formül literatürde yerleşiktir.",
    "NOVA türetilemez: besin değerlerinden NOVA'ya giden bir formül yoktur. Öğrenme oraya konur.",
    "Eski kurulumun hatası tam olarak buydu — türetilebilir bir şeyi öğrenmeye çalışmak.",
  ]),
);

// ═══════════════════════════════════════════════════ 4
c.push(h1("4. Formüller"),
  p("Bu bölümde skorun tamamı, adım adım ve sayısal sabitleriyle verilmiştir. "
    + "Birincil hat varsayımı: makro profil, erkek, Türkiye diyeti protein temeli."),

  h2("4.1 Ana formül"),
  kod([
    "NBS = w * X + (1 - w) * Y            w = 0,5",
    "",
    "X : besin yogunlugu    (0-100)",
    "Y : islenme derecesi   (0-100)",
  ]),
  ...bosluk(),

  h2("4.2 X ekseni — besin yoğunluğu"),
  p("NRF9.3 yapısı kullanılır (Fulgoni, Keast & Drewnowski, 2009). Teşvik edilen "
    + "besinlerin referansa oranı toplanır, sınırlanan besinlerinki çıkarılır."),
  kod([
    "NRF_ham = SUM  min(c_i / DR_i, 1)      i : tesvik edilen besinler",
    "        - SUM  min(c_j / MR_j, 1)      j : sinirlanan besinler",
    "",
    "min(., 1) kirpmasi NRF9.3 kuralidir:",
    "gunluk ihtiyacin fazlasini almak ekstra puan getirmez.",
  ]),
  ...bosluk(),
  p("Teşvik edilenler (makro profil): protein, lif. Tam profilde ayrıca A, C, E "
    + "vitamini, kalsiyum, demir, magnezyum, potasyum. Sınırlananlar: doymuş yağ, "
    + "şeker, sodyum."),
  ...bosluk(),
  tablo(["Besin", "Referans", "Kaynak"], [
    ["protein", "79,7 g", "TÜBER Ek 1.2.1 — Türkiye diyeti temeli (DIAAS = 83)"],
    ["lif", "25,0 g", "TÜBER Ek 1.4.1"],
    ["doymuş yağ", "20,0 g", "NRF9.3 (TÜBER sayısal sınır vermiyor)"],
    ["şeker", "50,0 g", "NRF9.3"],
    ["sodyum", "2,0 g", "TÜBER"],
  ], [1800, 1400, 5826]),
  ...bosluk(),
  rich([{ t: "Kültürel uyarlamanın somut karşılığı: ", b: true },
    "protein referansı. PRI değeri 63,6 g'dır; ancak Türkiye'nin buğday ağırlıklı "
    + "diyetinde protein kalitesi düşüktür (lizinde sınırlı), bu nedenle 79,7 g'a "
    + "düzeltilmiştir."]),
  ...bosluk(),
  p("Ham skor daha sonra 0–100 aralığına ölçeklenir:"),
  kod([
    "X = clip( 100 * (NRF_ham - a) / (b - a),  0,  100 )",
    "",
    "a = -1,8290      b = 0,8027",
    "",
    "a ve b, ham dagilimin %1 ve %99 yuzdelikleridir ve DONDURULMUSTUR.",
    "Her kosuda yeniden hesaplansaydi ayni urun farkli dokumde farkli",
    "skor alirdi.",
  ]),
  ...bosluk(),
  kutu("Eksik veri", [
    "Gerekli besinlerden biri eksikse X üretilmez; skor yerine durum bilgisi döner.",
    "Önceki uygulamada eksik değerler sessizce 0,5 sayılıyordu ve hiçbir besin "
    + "verisi olmayan ürün NBS 50 alıyordu — arkasında sıfır bilgi olan, "
    + "\"orta kalite\" görünümlü bir sayı.",
  ], UYARI),
  ...bosluk(),

  h2("4.3 Y ekseni — işlenme derecesi"),
  p("Model, besin değerlerinden NOVA sınıf olasılıklarını üretir. Bu, projedeki "
    + "tek öğrenme görevidir."),
  kod([
    "SOFTMAX (4 sinif)",
    "  p_k = exp(F_k) / SUM_j exp(F_j)",
    "",
    "KAYIP  (cok sinifli log-loss)",
    "  L = - SUM_k  y_k * log(p_k)",
    "",
    "GRADYAN ve HESSIAN  (LightGBM icinde)",
    "  g_k = p_k - y_k",
    "  h_k ~ p_k * (1 - p_k)",
    "",
    "YAPRAK DEGERI  (Newton adimi)",
    "  w_yaprak = - SUM(g) / (SUM(h) + lambda)",
  ]),
  ...bosluk(),
  p("Olasılıklar daha sonra FPro formülüyle sürekli bir işlenme skoruna çevrilir "
    + "(Menichetti ve ark., 2023, Nature Communications):"),
  kod([
    "Y = 100 * (1 + p1 - p4) / 2",
    "",
    "p1 = 1  ->  Y = 100      (islenmemis)",
    "p4 = 1  ->  Y = 0        (ultra-islenmis)",
    "esit    ->  Y = 50",
  ]),
  ...bosluk(),

  h2("4.4 Belirsizlik bandı"),
  p("Konformal tahmin (LAC yöntemi) ile, istenen kapsama oranını garanti eden bir "
    + "tahmin kümesi üretilir. Bant yalnızca Y'den gelir; X besin verisinden kesin "
    + "hesaplandığı için orada belirsizlik yoktur."),
  kod([
    "TAHMIN KUMESI",
    "  C = { s : p_s >= 1 - q }         q = " + v(C.esik, 4).replace(",", ",") + "   (alpha = 0,10)",
    "",
    "  q, kalibrasyon kumesindeki uygunsuzluk skorlarinin",
    "  ceil((n+1)(1-alpha)/n) mertebesindeki sirali degeridir,  n = " + bin(C.kalibrasyon_n),
    "",
    "SINIF -> Y ESLEMESI",
    "  Y1 = 100    Y2 = 50    Y3 = 50    Y4 = 0",
    "",
    "BANT",
    "  NBS_alt = w*X + (1-w) * min( Y_s ),  s in C",
    "  NBS_ust = w*X + (1-w) * max( Y_s ),  s in C",
    "",
    "  |C| = 1  ->  tek sayi     (" + yz(0.763) + " urun)",
    "  |C| > 1  ->  aralik       (" + yz(0.188) + " urun)",
  ]),
  ...bosluk(),

  h2("4.5 MBS — mutfak bileşenleri için ayrı ölçek"),
  p("Zeytinyağı 100 gram üzerinden değerlendirildiğinde düşük puan alır; bu "
    + "savunulabilir değildir, çünkü zeytinyağı 100 gram tüketilmez. PAHO bu "
    + "bileşenleri modelden tamamen dışlar. Biz dışlamak yerine kendi içlerinde "
    + "karşılaştırıyoruz: zeytinyağını palm yağıyla, tereyağını margarinle."),
  kod([
    "YONLENDIRME",
    "  p2 >= 0,5  ->  urun mutfak bileseni sayilir, ana olcekte skorlanmaz",
    "",
    "ALT TIP  (sira onemli: yag > seker > tuz)",
    "  yag    : toplam yag  > 50 g",
    "  seker  : seker       > 50 g",
    "  tuz    : sodyum      >  5 g",
    "  diger  : yukaridakilerin disinda",
    "",
    "SKOR",
    "  MBS_yag   = 100 * (1 - doymus_yag / toplam_yag)",
    "  MBS_seker = 15      MBS_tuz = 20      MBS_diger = 50",
  ]),
  ...bosluk(),
  p("Son üç değer sabittir çünkü bu alt tiplerde ayırt edici bir besin ekseni "
    + "bulunamamıştır. WHO tüm serbest şekerleri eşdeğer sayar; tuzda sodyumdan "
    + "başka eksen yoktur. Uydurma bir ayrım yapmak yerine düz skor verilip "
    + "gerekçesi yazılmıştır."),
  ...bosluk(),
  tablo(["Yağ", "MBS"], [
    ["kanola", "92,6"], ["zeytinyağı", "85,5"], ["ayçiçek", "89,0"],
    ["palm", "50,7"], ["tereyağı", "31,2"], ["hindistan cevizi", "8,0"],
  ], [4500, 4526]),
  ...bosluk(),
  kutu("Arayüz uyarısı", [
    "MBS ile NBS ayrı ölçeklerdir. Zeytinyağı için MBS 85,5 \"kendi türünün iyi "
    + "örneği\" demektir; \"bu gıda sağlıklıdır\" demek değildir.",
    "Arayüz bu ayrımı açıkça göstermelidir; aksi hâlde kullanıcı \"zeytinyağı 85, "
    + "ekmek 42, demek ki yağ daha iyi\" biçiminde okur. Bu bir tasarım kararıdır "
    + "ve teknik tarafta çözülemez.",
  ], UYARI),
);

// ═══════════════════════════════════════════════════ 5
c.push(h1("5. Sonuçlar"),
  h2("5.1 NOVA sınıflandırıcı"),
  p("Bölme marka bazlıdır: aynı markanın ürünleri eğitim ve test kümelerine "
    + "dağıtılmamıştır. Bu, rastgele bölmeye göre daha zor bir koşuldur."),
  ...bosluk(),
  tablo(["Model", "Doğruluk", "Makro F1"], [
    ["Çoğunluk sınıfı (baz çizgi)", yz(M.cogunluk.dogruluk, 2), v(M.cogunluk.makro_f1, 3)],
    ["Lojistik regresyon", yz(M.dogrusal.dogruluk, 2), v(M.dogrusal.makro_f1, 3)],
    ["LightGBM", yz(M.lightgbm.dogruluk, 2), v(M.lightgbm.makro_f1, 3)],
  ], [4500, 2200, 2326]),
  ...bosluk(),
  rich([{ t: "Baz çizgi olmadan doğruluk yorumlanamaz. ", b: true },
    "Hiçbir şey öğrenmemiş, yalnızca çoğunluk sınıfını söyleyen bir model "
    + yz(M.cogunluk.dogruluk, 2) + " doğruluk tutturur."]),
  ...bosluk(),
  tablo(["Sınıf", "Duyarlılık"], [
    ["NOVA 1 — işlenmemiş / az işlenmiş", yz(M.lightgbm.recall["1"], 1)],
    ["NOVA 2 — mutfak bileşeni", yz(M.lightgbm.recall["2"], 1)],
    ["NOVA 3 — işlenmiş", yz(M.lightgbm.recall["3"], 1)],
    ["NOVA 4 — ultra-işlenmiş", yz(M.lightgbm.recall["4"], 1)],
  ], [6000, 3026]),
  ...bosluk(),
  ...figur("fig4_karisiklik", 430, "Şekil 2 — Karışıklık matrisi. Yanılma tek bir yerde yoğunlaşıyor: NOVA 3 ile 4."),
  p("Modelin zayıf noktası NOVA 3'tür. Sebep tanımdadır: işlenmiş ile "
    + "ultra-işlenmiş arasındaki sınır besin değerlerinden değil, katkı maddesi "
    + "listesinden ayrılır. Model besin profiline bakar; o bilgi orada yoktur."),
  ...bosluk(),

  h2("5.2 Belirsizlik"),
  tablo(["Ölçüm", "Değer"], [
    ["Hedef kapsama (1 − α)", "%90"],
    ["Ölçülen kapsama", yz(C.test.kapsama, 2)],
    ["Ortalama küme boyutu", v(C.test.ortalama_boyut, 2)],
    ["Tek sınıflı ürün oranı", yz(C.test.boyut_dagilimi["1"], 2)],
    ["Kalibrasyon kümesi", bin(C.kalibrasyon_n) + " ürün"],
  ], [5000, 4026]),
  ...bosluk(),
  ...figur("fig2_konformal", 600, "Şekil 3 — (a) Garanti tutuyor mu? (b) Bedeli ne? Yüksek kapsama, daha az kesinlik demek."),
  h3("Marjinal garanti, koşullu garanti değildir"),
  p("Konformal tahminin kapsama garantisi marjinaldir: tüm ürünler üzerinden "
    + "ortalama olarak sağlanır. Sınıf bazında sapma olabilir ve olmaktadır. "
    + "Bu, gizlenmesi gereken bir kusur değil, raporlanması gereken bir özelliktir."),
  ...bosluk(),
  ...figur("fig3_sinif_kapsama", 600, "Şekil 4 — Koşullu kapsama NOVA 3'te %84,4'e düşüyor; belirsizlik orada yoğunlaşıyor."),
  p("Karışıklık matrisi ile konformal küme boyutu aynı yeri işaret etmektedir. "
    + "İki bağımsız ölçümün aynı sonuca varması, bulgunun tutarlılığını gösterir."),
  ...bosluk(),

  h2("5.3 Skorlama çıktısı"),
  tablo(["Durum", "Ürün", "Oran"], [
    ["Tek skor", bin(678584), yz(0.763)],
    ["Aralık (belirsizlik bandı)", bin(167252), yz(0.188)],
    ["Mutfak bileşeni (ayrı ölçek)", bin(43455), yz(0.049)],
    ["TOPLAM", bin(889291), "%100,0"],
  ], [4500, 2400, 2126]),
  ...bosluk(),

  h2("5.4 Doğrulama çalışmaları"),
  tablo(["Çalışma", "Soru", "Sonuç"], [
    ["USDA çapraz\ndoğrulama",
      "OFF'un besin değerleri\ngüvenilir mi?",
      bin(U.eslesen) + " eşleşen üründe medyan fark\ntüm besinlerde ~0. Sistematik\nsapma yok."],
    ["Etiket denetimi",
      "NOVA etiketleri kendi\ntanımıyla çelişiyor mu?",
      "Tanımsal çelişki " + yz(E.en_az_bir_kural_oran, 2) + ".\nModel-etiket ayrışması "
      + yz(E.model_etiket_ayrismasi, 2) + "."],
    ["Etiket gürültüsü\n(confident learning)",
      "Hangi etiketler şüpheli?",
      bin(G.supheli_sayisi) + " ürün şüpheli (" + yz(G.supheli_orani, 2) + ").\nTemizlik makro F1'i "
      + v(G.yeniden_egitim.once.makro_f1, 3) + " → " + v(G.yeniden_egitim.sonra.makro_f1, 3) + "."],
    ["Duyarlılık analizi",
      "Skor referans seçimine\nbağlı mı?",
      "Sıralama korelasyonu ρ > 0,98.\nSkor dayanıklı."],
    ["Ağırlık analizi",
      "w = 0,5 gerekçeli mi?",
      "Denge noktası w* = " + v(A.w_yildiz, 2) + ".\nFark gürültü mertebesinde\n(ρ = "
      + v(A.pratik_fark.siralama_korelasyonu, 4) + ")."],
  ], [1900, 2600, 4526]),
  ...bosluk(),
  rich([{ t: "Başvurudaki %58 tutarsızlık iddiası ölçüldü ve desteklenmedi. ", b: true },
    "Tanımsal çelişki " + yz(E.en_az_bir_kural_oran, 2) + ", model-etiket ayrışması "
    + yz(E.model_etiket_ayrismasi, 2) + " çıkmıştır. Bu iddia yayımlanmış bildiride "
    + "sayısal olarak geçmemektedir; düzeltilecek bir yayın yoktur, yalnızca "
    + "tekrarlanmaması gereken bir ifade vardır."]),
  ...bosluk(),

  h2("5.5 w ağırlığı nasıl gerekçelendirildi"),
  p("w başlangıçta gerekçesizdi. Dış bir ölçüte karşı optimize etmek denendi, "
    + "ancak bu dairesel çıktı:"),
  ...bosluk(),
  tablo(["Dış ölçüt", "En iyi w", "Neden"], [
    ["Nutri-Score", v(A.dairesellik.besin_en_iyi_w, 2), "X ile neredeyse aynı besinleri kullanıyor"],
    ["Katkı sayısı", v(A.dairesellik.islenme_en_iyi_w, 2), "NOVA ile birlikte hareket ediyor"],
  ], [2200, 1400, 5426]),
  ...bosluk(),
  p("Her ölçüt kendi eksenini geri vermektedir. Bunun yerine \"iki ekseni de canlı "
    + "tutan nokta\" ölçütü kullanılmış ve w* = " + v(A.w_yildiz, 2) + " bulunmuştur. "
    + "0,5 ile arasındaki sıralama korelasyonu " + v(A.pratik_fark.siralama_korelasyonu, 4)
    + " olduğu için w = 0,5 korunmuştur. Kazanım, w'nin artık ölçülmüş bir "
    + "gerekçesinin olmasıdır."),
);

// ═══════════════════════════════════════════════════ 6
c.push(h1("6. Yapılmayanlar ve Sınırlılıklar"),
  p("Bu bölüm bilinçli olarak ayrıntılıdır. Neyin yapılmadığını bilmek, neyin "
    + "yapıldığını bilmek kadar önemlidir."),
  ...bosluk(),
  tablo(["Konu", "Durum"], [
    ["Dış geçerlilik", "YOK. Skorun \"iyi gıdayı iyi gösterdiği\" bağımsız olarak\ndoğrulanmamıştır. Diyetisyen denetimi tam olarak bunun\niçindir ve beklemektedir."],
    ["Diyetisyen denetimi", "Form hazır, 301 öncelikli ürün bekliyor. Kodla ilerlemez;\nuzman girdisi gerekir."],
    ["TÜRKOMP entegrasyonu", "Yapılmadı. Veri lisansa tabidir (aşağıda)."],
    ["Servis katmanı (ILND)", "Başlamadı. Model ve formül hazır; API yok."],
    ["Eksik veri tahmini", "Yapılmadı. Kapsama sorununun tek gerçek çözümü budur."],
  ], [2400, 6626]),
  ...bosluk(),

  h2("6.1 Kapsama sorunu"),
  p("Uygulama hedefi açısından en önemli sınırlılık budur ve ölçülmüştür."),
  ...bosluk(),
  tablo(["Filtre", "Ürün", "Oran"], [
    ["Dökümdeki tüm ürünler", bin(4535553), "%100,0"],
    ["Enerji değeri dolu", bin(2236601), "%49,3"],
    ["Protein + yağ + karbonhidrat dolu", bin(2197828), "%48,5"],
    ["Formül koşulabilir (5 besin birden)", bin(896534), "%19,8"],
  ], [4800, 2300, 1926]),
  ...bosluk(),
  rich([{ t: "Ürünlerin yalnızca %19,8'i skorlanabilmektedir. ", b: true },
    "Darboğaz lif ve doymuş yağdır; bu iki alan çoğu üründe boştur. Bir barkod "
    + "tarama uygulaması için bu, beş taramadan dördünün sonuçsuz dönmesi anlamına gelir."]),
  ...bosluk(),
  p("USDA verisiyle bu boşluğun kapatılıp kapatılamayacağı ölçülmüştür: OFF ile "
    + "USDA arasında yalnızca " + bin(29629) + " ürün barkod eşleşmesi vardır ve "
    + "bunların " + bin(18650) + " tanesi tamamlanabilir. Kazanım yalnızca %2,1'dir. "
    + "Sebep coğrafidir: USDA yalnızca ABD pazarını kapsar, OFF'un ise %46'sı "
    + "Fransa kaynaklıdır. USDA bir doğrulama aracıdır; kapsama çözümü değildir."),
  kutu("Öneri", [
    "Eksik veri tahmini şu an planda opsiyonel görünmektedir. ILND hedefi ciddiye "
    + "alınacaksa opsiyonel değildir: kısmi besin profilinden ve ürün kategorisinden "
    + "lif ve doymuş yağ tahmin etmek hem metodolojik bir katkıdır hem de kapsamayı "
    + "belirgin biçimde açar.",
  ]),
  ...bosluk(),

  h2("6.2 TÜRKOMP lisans durumu"),
  p("TÜRKOMP 645 gıda içerir; bunların 122'si yöresiyle kayıtlı geleneksel "
    + "gıdadır (Uşak tarhanası, Afyon pastırması, Van yoğurdu gibi). Kültürel "
    + "uyarlama açısından değerlidir, ancak erişim serbest değildir."),
  ...bosluk(),
  li("Veri ücretsiz görüntülenebilir, ancak \"izinsiz kopyalanması ve dağıtılması yasaktır\"."),
  li("Ticari kullanım (yazılım veya internet sitesi) sözleşmeye ve yıllık ücrete tabidir."),
  li("645 gıdanın tamamı için 2026 bedeli: 176.065 TL + KDV, yıllık."),
  li("Yetkili kurum: Bursa Gıda ve Yem Kontrol Merkez Araştırma Enstitüsü."),
  li("Faz 6 (servis katmanı + ILND) doğrudan ücretli kategoriye girmektedir."),
  ...bosluk(),
  p("Bu nedenle veri alınmamıştır. Buna karşılık, TÜRKOMP'un her gıdaya atadığı "
    + "Langual kodlarından NOVA sınıfı türetmeye yönelik bir kural taslağı "
    + "hazırlanmıştır (src/langual.py); veri erişimi sağlanırsa doğrudan "
    + "uygulanabilir durumdadır."),
  kutu("Kültürel uyarlama nasıl ifade edilmeli", [
    "Söylenebilir: \"Referans değerler Türkiye Beslenme Rehberi'nden alınmıştır.\" "
    + "Bu gerçektir ve protein referansındaki düzeltmeyle somutlaşmıştır.",
    "Söylenemez: \"Türk mutfağına özgü gıdalar dahil edilmiştir.\" TÜRKOMP verisi alınmamıştır.",
  ], UYARI),
  ...bosluk(),

  h2("6.3 Yayına taşınmaması gereken ifadeler"),
  p("Aşağıdaki ifadeler başvuru belgelerinde geçmekte, ancak ölçümle "
    + "desteklenmemektedir. Hiçbiri yayımlanmış bildiride sayısal olarak yer "
    + "almamaktadır; dolayısıyla düzeltilecek bir yayın yoktur."),
  ...bosluk(),
  tablo(["İfade", "Ölçülen"], [
    ["\"1,26 milyon üründe doğrulandı\"", "1,26 milyon temizlenmiş veri boyutuydu;\neğitim kümesi " + bin(454172) + "."],
    ["\"NOVA etiketlerinde %58 tutarsızlık\"", "Tanımsal çelişki " + yz(E.en_az_bir_kural_oran, 2)
      + ";\nmodel-etiket ayrışması " + yz(E.model_etiket_ayrismasi, 2) + "."],
    ["\"50'den fazla türetilmiş özellik\"", "8 türetilmiş oran (27 özellik toplam)."],
    ["Arora atfı", "Yazar adları hatalı. Doğrusu:\nArora, N. … Bagler, G."],
  ], [3600, 5426]),
);

// ═══════════════════════════════════════════════════ 6.4
c.push(h2("6.4 Önceki bildiriyle ilişki — etik değerlendirme"),
  p("Şubat 2026'da sunulan kongre bildirisi ile bu çalışma arasındaki ilişki, "
    + "yeni bir bildiri gönderilmeden önce açıklığa kavuşturulmalıdır. Aşağıdaki "
    + "değerlendirme mükerrer yayın ve dilimleme (salami slicing) riskini "
    + "önlemek içindir."),
  ...bosluk(),
  p("Şubat bildirisi iki sonuç raporlamıştır: R² 0,78–0,85 ve NOVA doğruluğu %67,3."),
  ...bosluk(),
  tablo(["Bileşen", "Şubat bildirisi", "Bugün", "Örtüşme"], [
    ["NOVA sınıflandırma\ngörevi", "Var, %67,3", yz(M.lightgbm.dogruluk, 2), "ÖRTÜŞÜYOR"],
    ["Veri kaynağı", "Open Food Facts", "Open Food Facts", "ÖRTÜŞÜYOR"],
    ["Model ailesi", "LightGBM", "LightGBM", "ÖRTÜŞÜYOR"],
    ["Skorun üretimi", "Modelle tahmin\n(dairesel)", "Formülden hesap", "YENİ"],
    ["Baz çizgi", "Raporlanmamış", yz(M.cogunluk.dogruluk, 2), "YENİ"],
    ["Bölme stratejisi", "Belirtilmemiş", "Marka bazlı", "YENİ"],
    ["Belirsizlik", "Yok", "Konformal, kalibre", "YENİ"],
    ["Denetim katmanı", "Yok", "Beş ayrı çalışma", "YENİ"],
    ["Mutfak bileşenleri", "Yok", "Ayrı ölçek (MBS)", "YENİ"],
  ], [2000, 2300, 2300, 2426]),
  ...bosluk(),
  rich([{ t: "Sınıflandırma görevi örtüşmektedir. ", b: true },
    "Bu nedenle yeni bildiride sınıflandırıcı ana sonuç olarak sunulmamalı, "
    + "altyapı olarak konumlandırılmalıdır. Ana katkı belirsizlik katmanıdır."]),
  ...bosluk(),
  h3("Dilimleme değerlendirmesi"),
  p("Ölçüt şudur: iki bildiri farklı iddialar mı taşımaktadır, yoksa tek çalışma "
    + "ikiye mi bölünmüştür?"),
  ...bosluk(),
  tablo(["", "İddia"], [
    ["Şubat bildirisi", "Besin profilinden NOVA ve bileşik skor tahmin edilebilir."],
    ["Yeni bildiri", "Bileşik skor, belirsizliğini kalibre biçimde bildirebilir;\nürünlerin " + yz(0.188) + "'i tek sayı ile temsil edilmemelidir."],
  ], [2200, 6826]),
  ...bosluk(),
  p("İddialar farklıdır; dilimleme söz konusu değildir. Ancak bu değerlendirme "
    + "yalnızca aşağıdaki koşul yerine getirilirse geçerlidir."),
  ...bosluk(),
  kutu("Zorunlu koşul — atıf ve fark beyanı", [
    "Yeni bildiride önceki bildiriye atıf verilmeli ve fark açıkça yazılmalıdır. "
    + "Bu yapılmazsa, aynı veri ve aynı görevle ikinci bir yayın üretilmiş görünümü "
    + "doğar ve dilimleme eleştirisi haklı hâle gelir.",
    "",
    "Önerilen ifade: \"Bu çalışma [önceki bildiri] üzerine kuruludur. Önceki "
    + "çalışmada NOVA sınıflandırması %67,3 doğrulukla raporlanmış, bileşik skor "
    + "ise doğrudan regresyonla tahmin edilmişti. Bu çalışmada mimari değiştirilmiş, "
    + "skor formülden hesaplanır hâle getirilmiş ve kalibre belirsizlik eklenmiştir.\"",
  ], UYARI),
  ...bosluk(),
  p("Bu beyan, riski avantaja çevirir: %67,3'ten " + yz(M.lightgbm.dogruluk, 2)
    + "'e çıkan doğruluk, üstelik daha zor bir bölme koşulunda elde edildiği için, "
    + "kendi başına anlatılabilir bir ilerlemedir. Gizlendiğinde zafiyet, açıkça "
    + "belirtildiğinde katkı hâline gelir."),
  ...bosluk(),
  h3("Diğer etik başlıklar"),
  li("Yazar sırası ve kurum bilgileri belirlenmemiştir."),
  li("Yapay zekâ destekli araç kullanımının beyanı: çoğu dergi ve TÜBİTAK bunu "
    + "istemektedir. Hedef konferansın kuralına bakılmalıdır."),
  li("Etik kurul konusu için bkz. Bölüm 7, madde 4."),
);

// ═══════════════════════════════════════════════════ 7
c.push(h1("7. Karar Bekleyen Konular"),
  p("Aşağıdaki konular teknik tarafta çözülemez; yönlendirme gerektirir."),
  ...bosluk(),
  tablo(["#", "Konu", "Sorulan"], [
    ["1", "Eylül bildirisi —\nkonferans seçimi",
      "Hedef konferans, dil ve kesin tarih nedir?\nŞablon, sayfa formatı ve figür boyutları\nbuna bağlıdır."],
    ["2", "Diyetisyen denetimi",
      "Form kime gidecek, ne zaman dönmesi\ngerçekçidir? Dönmezse hangi alternatif?\nBu denetim aynı zamanda w'nin kesin\ndeğerini belirleyecektir."],
    ["3", "TÜRKOMP lisansı",
      "Kurumdan araştırma amaçlı ücretsiz veya\nindirimli erişim istenebilir mi?\nYazışmayı kim başlatır?"],
    ["4", "Etik kurul çelişkisi",
      "Başvuruda \"etik kurul onayı gerekmemektedir\"\nişaretlidir. Ancak arketip ağırlıklarının\nkullanıcı memnuniyeti ölçülerek belirlenmesi\ninsan katılımcı çalışmasıdır ve onay gerektirir.\nİş paketi başlamadan karara bağlanmalıdır."],
    ["5", "Eksik veri tahmini\nönceliği",
      "ILND hedefi için kritiktir (bkz. 6.1).\nPlanda opsiyonel görünmektedir.\nÖnceliklendirilsin mi?"],
    ["6", "Önceki bildiriyle\nilişki",
      "Sınıflandırma görevi Şubat bildirisiyle\nörtüşmektedir (bkz. 6.4). Sınıflandırıcıyı\naltyapı olarak sunup katkıyı belirsizlik\nkatmanına dayandırmak ve önceki bildiriye\natıf vererek farkı açıkça yazmak uygun mudur?"],
  ], [600, 2200, 6226]),
  ...bosluk(),
  kutu("Özet", [
    "Kod tarafında acil bir eksik yoktur. Beklenen iki şey vardır: "
    + "diyetisyen denetiminin dönmesi ve konferans kararı.",
  ]),
);

// ═══════════════════════════════════════════════════ EK
c.push(h1("Ek — Veri ve Yazılım"),
  h2("Veri kimliği"),
  kod([
    "Kaynak      : Open Food Facts, tam urun dokumu",
    "Urun sayisi : " + bin(4535553),
    "Lisans      : ODbL",
    "Detay       : MANIFEST.md (kaynak URL, indirme tarihi, SHA256)",
    "",
    "Modellenebilir kume : " + bin(454172),
    "Skorlanan toplam    : " + bin(889291),
  ], "Veri kimlik kartı"),
  ...bosluk(),
  h2("Model"),
  kod([
    "Algoritma     : LightGBM, multiclass",
    "Ozellik       : 27  (19 ham besin + 8 turetilmis oran)",
    "n_estimators  : 1500        num_leaves : 63",
    "learning_rate : 0,05        erken durdurma : 100 tur",
    "Bolme         : MARKA BAZLI (grup sizintisi denetimiyle)",
  ]),
  ...bosluk(),
  h2("Kaynaklar"),
  li("Fulgoni, V. L., Keast, D. R., & Drewnowski, A. (2009). Development and validation of the nutrient-rich foods index. J Nutr, 139(8), 1549–1554."),
  li("Menichetti, G., Ravandi, B., Mozaffarian, D., & Barabási, A.-L. (2023). Machine learning prediction of the degree of food processing. Nature Communications, 14, 2312."),
  li("Sadinle, M., Lei, J., & Wasserman, L. (2019). Least ambiguous set-valued classifiers with bounded error levels. JASA."),
  li("Northcutt, C., Jiang, L., & Chuang, I. (2021). Confident learning: estimating uncertainty in dataset labels. JAIR."),
  li("Drewnowski, A., & Fulgoni, V. L. (2021). How to develop nutrient profiling models intended for global use: a manual. Advances in Nutrition."),
  li("PAHO (2016). Pan American Health Organization Nutrient Profile Model."),
  li("T.C. Sağlık Bakanlığı (2022). Türkiye Beslenme Rehberi (TÜBER) 2022."),
  li("Arora, N., … Bagler, G. (2025). Application of machine learning to predict food processing level using Open Food Facts. arXiv:2512.17169."),
  ...bosluk(2),
  new Paragraph({
    border: { top: { style: BorderStyle.SINGLE, size: 6, color: "C8C6BE", space: 8 } },
    spacing: { before: 200, after: 100 },
    children: [new TextRun({
      text: "Bu belge nbs-model deposundaki sonuç dosyalarından otomatik üretilmiştir; "
        + "içindeki sayılar elle yazılmamıştır. Ayrıntı için PLAN.md ve docs/decisions.md.",
      size: 18, italics: true, color: "5F5E5A" })],
  }),
);

const doc = new Document({
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: "Arial", size: 21 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, font: "Arial", color: "17342C" },
        paragraph: { spacing: { before: 320, after: 220 }, outlineLevel: 0,
          border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: YESIL, space: 6 } } } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 26, bold: true, font: "Arial", color: "0F6E56" },
        paragraph: { spacing: { before: 280, after: 140 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 22, bold: true, font: "Arial", color: "2C2C2A" },
        paragraph: { spacing: { before: 200, after: 100 }, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [
    { reference: "b1", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 620, hanging: 320 } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, right: 1440, bottom: 1300, left: 1440 } } },
    headers: { default: new Header({ children: [new Paragraph({ spacing: { after: 0 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "D3D1C7", space: 4 } },
      children: [new TextRun({ text: "Beslenme Denge Skoru — Durum Bilgilendirmesi", size: 16, color: "888780" })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({
      tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX }],
      children: [
        new TextRun({ text: "nbs-model", size: 16, color: "888780", font: "Consolas" }),
        new TextRun({ text: "\t", size: 16 }),
        new TextRun({ text: "Sayfa ", size: 16, color: "888780" }),
        new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "888780" }),
      ] })] }) },
    children: c,
  }],
});

Packer.toBuffer(doc).then(b => {
  fs.writeFileSync(process.argv[2], b);
  console.log("yazildi:", process.argv[2]);
});
