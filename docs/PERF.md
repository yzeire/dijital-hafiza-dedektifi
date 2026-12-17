# Performans Ölçümleri ve Bütçeler

Bu dosya projenin performans bütçelerini ve `scripts/bench.py` ile alınan ölçümleri kaydeder.

## Hedef bütçeler (Tablo 10.1 & İlke 2)
| Metrik | Hedef | Ölçülen | Faz |
|---|---|---|---|
| Soğuk açılış (`app.core.config`) | — | 13,09 ms | Faz 01 |
| Hibrit arama (500 kayıt) | < 500 ms | Bekliyor | Faz 09 / 12 |
| TF-IDF yedek arama (500 kayıt) | < 250 ms | Bekliyor | Faz 09 / 12 |
| OCR işleme (tek görsel) | < 4 sn | Bekliyor | Faz 06 / 12 |
