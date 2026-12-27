# Performans Ölçümleri ve Bütçeler

Bu dosya projenin performans bütçelerini ve `scripts/bench.py` ile alınan ölçümleri kaydeder.

## Hedef bütçeler (Tablo 10.1 & İlke 2)
| Metrik | Hedef | Ölçülen | Faz |
|---|---|---|---|
| Soğuk açılış (`app.core.config`) | — | 13,09 ms | Faz 01 |
| Hibrit arama (500 kayıt) | < 500 ms | p50: 86,57 ms · p95: 128,53 ms (MiniLM, çevrimdışı) | Faz 09 |
| TF-IDF yedek arama (500 kayıt) | < 250 ms | p50: 20,73 ms · p95: 57,04 ms | Faz 09 |
| OCR işleme (tek görsel) | < 4 sn | 2,29 sn ort. (%100,0 doğruluk, 5 sentetik görsel, Tesseract 5) | Faz 06 |
| Toplu embedding reindex (500 kayıt, CPU) | Ölçülecek | 110,60 sn (~0,22 sn/kayıt, `batch_size=32`, çevrimdışı) | Faz 08 |

## Faz 06 — `scripts/ocr_eval.py` Çıktısı (TesseractEngine, 5 sentetik görsel)
- `kafe_acik_tema.png`: doğruluk **%100,0** · süre **4,67 sn** (ilk çağrı) · güven %95,8
- `kitap_koyu_tema.png`: doğruluk **%100,0** · süre **1,97 sn** · güven %96,0
- `toplanti_kucuk_punto.png`: doğruluk **%100,0** · süre **1,83 sn** · güven %94,3
- `cok_satirli_not.png`: doğruluk **%100,0** · süre **1,55 sn** · güven %95,9
- `ingilizce_teknik.png`: doğruluk **%100,0** · süre **1,44 sn** · güven %93,5
- **Ortalama:** doğruluk **%100,0** (hedef ≥ %88) · süre **2,29 sn/görsel** (hedef < 4,00 sn)

## Faz 08 — `scripts/reindex_all.py` Çıktısı (500 Sentetik Kayıt, CPU, Çevrimdışı)
- Model: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (`revision=e8f8c211226b894fcb81acc59f3b34ba3efd5f42`)
- Ayarlar: CPU, `batch_size=32`, `HF_HUB_OFFLINE=1`, 384-D L2-normalize `float32` BLOB
- Sonuç: `toplam=500, indekslenen=500, atlanan=0, bozuk_onarilan=0` · toplam süre **110,60 sn** (~0,22 sn/kayıt)

## Faz 09 — `scripts/bench.py` ve `scripts/eval_top3.py` Çıktıları (500 Kayıt & 30 Türkçe Sorgu)
- **Hibrit arama (500 kayıt, 30 tekrar, gerçek MiniLM, çevrimdışı):** p50 **86,57 ms** · p95 **128,53 ms** (bütçe < 500 ms)
- **TF-IDF yedek (500 kayıt, 30 tekrar):** p50 **20,73 ms** · p95 **57,04 ms** (bütçe < 250 ms)
- **Filtreli hibrit (tür + etiket ön filtresi, 500 kayıt):** p50 **73,57 ms** · p95 **198,27 ms**
- **Top-3 isabet oranı (`tests/eval/queries_tr.json`, 30 Türkçe doğal dil sorgusu, 50 sentetik kayıt):**
  - Hibrit (MiniLM + FTS5): **30/30 (%100,0)** (hedef ≥ %80)
  - TF-IDF yedek (word + char_wb 3–5 + FTS5): **29/30 (%96,7)**
