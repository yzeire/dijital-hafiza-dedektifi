# Performans Ölçümleri ve Bütçeler

Bu dosya projenin performans bütçelerini ve `scripts/bench.py` ile alınan ölçümleri kaydeder.

## Hedef bütçeler (Tablo 10.1 & İlke 2)
| Metrik | Hedef | Ölçülen | Faz |
|---|---|---|---|
| Soğuk açılış (`app.core.config`) | — | 13,09 ms | Faz 01 |
| Hibrit arama (500 kayıt) | < 500 ms | Bekliyor | Faz 09 / 12 |
| TF-IDF yedek arama (500 kayıt) | < 250 ms | Bekliyor | Faz 09 / 12 |
| OCR işleme (tek görsel) | < 4 sn | 2,29 sn ort. (%100,0 doğruluk, 5 sentetik görsel, Tesseract 5) | Faz 06 |

## Faz 06 — `scripts/ocr_eval.py` Çıktısı (TesseractEngine, 5 sentetik görsel)
- `kafe_acik_tema.png`: doğruluk **%100,0** · süre **4,67 sn** (ilk çağrı) · güven %95,8
- `kitap_koyu_tema.png`: doğruluk **%100,0** · süre **1,97 sn** · güven %96,0
- `toplanti_kucuk_punto.png`: doğruluk **%100,0** · süre **1,83 sn** · güven %94,3
- `cok_satirli_not.png`: doğruluk **%100,0** · süre **1,55 sn** · güven %95,9
- `ingilizce_teknik.png`: doğruluk **%100,0** · süre **1,44 sn** · güven %93,5
- **Ortalama:** doğruluk **%100,0** (hedef ≥ %88) · süre **2,29 sn/görsel** (hedef < 4,00 sn)
