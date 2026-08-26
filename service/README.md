# service/ — NBS skorlama servisi

`PLAN.md` Faz 6 bunu ayrı bir repo (`nbs-api`) olarak işaretliyor. Burada
duruyor çünkü `src/nbs.py`, `src/mutfak.py` ve `src/config.py`'yi doğrudan
kullanıyor. Taşınırken o üç dosya da yanına alınır.

## İki katman

| | Girdi | Gecikme | Model | Kapsam |
|---|---|---|---|---|
| **Arama** | barkod | 0,16 ms | yüklenmez | 889.291 ürün |
| **Canlı** | besin değerleri | ~7 ms | gerekli | sınırsız |

Ayrım önemli: model soğuk yüklemesi **26 saniye** sürüyor. Aramanın ondan
bağımsız olması, servisin ilk istekten itibaren cevap vermesini sağlıyor.
Model ilk canlı skorlama isteğinde tembel yükleniyor.

## Kurulum

```
python -m src.disa_aktar          # katalog SQLite'ı üretir (118 MB)
pip install fastapi uvicorn
uvicorn service.api:app --reload
```

`fastapi` ve `uvicorn` ana `requirements.txt`'te yok — bilerek. Araştırma
hattı servis bağımlılığı taşımasın.

## Uç noktalar

```
GET  /saglik           servis + katalog durumu
GET  /urun/{barkod}    katalog araması
POST /skorla           besin değerlerinden canlı skorlama
```

## Sözleşme — çıplak sayı dönmüyor

Her cevapta `durum` var ve arayüz ona bakmak **zorunda**:

| `durum` | Arayüz ne yapar |
|---|---|
| `tamam` | tek skor gösterir |
| `aralikli` | **bant** gösterir — model emin değil (ürünlerin %18,8'i) |
| `mutfak_bileseni` | **MBS**, ayrı ölçek. NBS ile yan yana konmaz |
| `eksik_veri` | skor yok; kullanıcıdan besin değeri ister |

`404` bir hata değil, akışın normal dalı: ürün katalogda yoksa uygulama
kullanıcıdan besin değeri isteyip `/skorla`'ya gönderir.

## Arayüz uyarısı

MBS ile NBS **ayrı ölçeklerdir**. Zeytinyağı için MBS 85,5 "kendi türünün iyi
örneği" demektir, "bu gıda sağlıklıdır" demek değildir. Yan yana konursa
kullanıcı "zeytinyağı 85, ekmek 42, demek ki yağ daha iyi" diye okur.
Bu bir tasarım kararıdır ve teknik tarafta çözülemez.
