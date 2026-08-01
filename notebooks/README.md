# notebooks/ — keşif alanı

Burası **denemelerin** yeri. Serbestçe dağınık olabilir.

## Tek kural

> **Yayına giren hiçbir sayı notebook'tan çıkmaz.**

Bir grafik, tablo veya metrik makaleye ya da BAP raporuna girecekse, onu üreten
kod `src/` altında bir dosyada yaşamalı ve komut satırından çalışabilmeli.

## Neden

Notebook'lar gizli durum taşır. Hücreleri sırasız çalıştırırsın, bir değişkeni
silersin ama bellekte kalır, üç gün sonra aynı notebook aynı sonucu vermez.
Git'te de düzgün karşılaştırılamazlar — çıktılar da dosyaya gömüldüğü için her
çalıştırma sahte bir değişiklik üretir.

Bildirideki R²=0,999 olayı tam olarak bu tür bir ortamda gözden kaçar.

## Akış

```
notebooks/  →  bir şey işe yarıyor mu, bak
                        ↓
                  işe yarıyorsa
                        ↓
src/        →  fonksiyon olarak yaz
tests/      →  davranışını kilitle
```

## Çalıştırma

```
.venv/Scripts/python.exe -m jupyter lab notebooks/
```

Çekirdek olarak `.venv` seçilmeli — sistem Python'unda `duckdb` yok.

## Mevcut dosyalar

- `01_x_dagilimi.ipynb` — X ekseninin dağılımı. Kalibrasyonun neden gerektiği,
  NOVA gruplarına göre yayılım, TÜBER–ABD farkının nerede yoğunlaştığı.
- `nrf_demo.py` — NRF9.3'ün ilk denemesi. Referans değerler ABD DV'si,
  TÜBER kararından önce yazıldı. Kalıcı değil, kayıt olarak duruyor.

## Çıktılar neden commit'li

Grafikleri görmek için defteri çalıştırmak gerekmesin diye. Bedeli: her
çalıştırma git'te büyük bir değişiklik üretir. Defter sık değişmeye
başlarsa çıktıları temizleyip commit etmeye geçeriz:

```
jupyter nbconvert --clear-output --inplace notebooks/*.ipynb
```
