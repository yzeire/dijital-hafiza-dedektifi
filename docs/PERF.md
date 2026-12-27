# Performans Ölçümleri ve Bütçeler

Bu dosya projenin performans bütçelerini ve `scripts/bench.py` ile alınan ölçümleri kaydeder.

## Hedef bütçeler (Tablo 10.1 & İlke 2)
| Metrik | Hedef | Ölçülen | Faz |
|---|---|---|---|
| Soğuk açılış (modelsiz uygulama başlangıcı) | < 3000 ms | **1064,78 ms** (öncesi: 6925,08 ms — 6,5× hızlı) | Faz 12 |
| İlk arama (gerçek MiniLM model yükü dahil) | Spinner ile görünür | **2851,03 ms** (~2,85 sn, çevrimdışı) | Faz 12 |
| Vektör benzerliği (500×384 `float32`) | < 10 ms | p50: **0,324 ms** · p95: **2,395 ms** | Faz 12 |
| Vektör benzerliği (2000×384 `float32`) | < 10 ms | p50: **1,815 ms** · p95: **3,729 ms** | Faz 12 |
| Hibrit arama (500 kayıt, gerçek MiniLM) | < 500 ms | p50: **86,57 ms** · p95: **128,53 ms** (çevrimdışı) | Faz 09 / 12 |
| Hibrit arama (2000 kayıt, motor hattı) | < 500 ms | p50: **22,47 ms** · p95: **45,66 ms** | Faz 12 |
| TF-IDF yedek arama (500 kayıt) | < 250 ms | p50: **13,97 ms** · p95: **29,19 ms** | Faz 12 |
| TF-IDF yedek arama (2000 kayıt) | < 250 ms | p50: **23,18 ms** · p95: **33,37 ms** | Faz 12 |
| OCR işleme (tek görsel) | < 4 sn | **2,29 sn** ort. (%100,0 doğruluk, 5 sentetik görsel, Tesseract 5) | Faz 06 / 12 |
| Bellek (RSS — modelsiz / 500–2000 kayıt) | Makul | **118,12 MB** (500) · **131,10 MB** (2000) | Faz 12 |
| Bellek (RSS — gerçek MiniLM + PyTorch yüklü) | Makul | **1824,21 MB** (ilk anlamsal aramada tek sefer yüklenir) | Faz 12 |
| Toplu embedding reindex (500 kayıt, CPU) | Ölçülecek | 110,60 sn (~0,22 sn/kayıt, `batch_size=32`, çevrimdışı) | Faz 08 |

## Faz 12 — Önce / Sonra İyileştirme Tablosu (`scripts/bench.py --scales 500 2000 --runs 20`)
| Ölçüt | Önce (Faz 09) | Sonra (Faz 12) | Değişim | Bütçe |
|---|---|---|---|---|
| Soğuk açılış (modelsiz, temiz alt süreç) | 6925,08 ms | **1064,78 ms** | **-%84,6 (6,5× hızlı)** | < 3000 ms ✅ |
| Vektör 500×384 (p50 / p95) | 1,228 / 3,980 ms | **0,324 / 2,395 ms** | **p50 -%73,6** | < 10 ms ✅ |
| Vektör 2000×384 (p50 / p95) | 7,839 / 13,619 ms | **1,815 / 3,729 ms** | **p95 -%72,6** | < 10 ms ✅ |
| Hibrit arama 2000 kayıt (p50 / p95) | 30,77 / 51,29 ms | **22,47 / 45,66 ms** | **p50 -%27,0** | < 500 ms ✅ |
| TF-IDF yedek 2000 kayıt (p50 / p95) | 28,16 / 38,54 ms | **23,18 / 33,37 ms** | **p50 -%17,7** | < 250 ms ✅ |
| Bellek RSS (500 / 2000 kayıt, modelsiz) | 119,46 / 133,09 MB | **118,12 / 131,10 MB** | -1,5 MB | Makul ✅ |

### `cProfile` Bulguları — En Yavaş 5 Uygulama Fonksiyonu (500 Kayıt, 20 Tekrar)
**Önce (darboğaz tespiti):**
1. `app/services/search/tfidf.py:235:search` — `tottime=32,94 ms · cumtime=398,12 ms` (tüm adaylar üzerinde Python döngüsü)
2. `app/services/search/vector_index.py:92:score_candidates` — `tottime=19,77 ms · cumtime=40,88 ms` (eleman bazlı Python clip/dict ve non-contiguous dilimleme)
3. `app/services/search/tfidf.py:32:query_fts_bm25_scores` — `tottime=18,79 ms · cumtime=87,96 ms` (sabit `LIMIT 500`)
4. `app/services/search/hybrid.py:94:search` — `tottime=16,84 ms · cumtime=323,86 ms` (çift `ensure_loaded` + tüm aday kümede Python döngüsü)
5. `app/db/repositories/items.py:154:list_candidate_ids` — `tottime=13,11 ms · cumtime=46,99 ms` (etiket JOIN'i yokken gereksiz `SELECT DISTINCT`)

**Uygulanan iyileştirmeler:**
- **Soğuk açılış & tembel import:** `app/core/container.py` ve `app/services/search/tfidf.py` içindeki ağır importlar (`scipy`, `sklearn`, OCR/embedding motorları, `streamlit`) tembel hale getirildi → soğuk açılış 6,93 sn → 1,06 sn.
- **Arama & vektör:** `VectorIndex` matrisi `np.ascontiguousarray(..., dtype=np.float32)` yapıldı; `np.clip` + O(N) `np.argpartition` aday dilimleme eklendi; `HybridSearchEngine` çift `ensure_loaded` çağrısı kaldırıldı; `query_fts_bm25_scores` parametreli `LIMIT ?` ile sınırlandı. (`score_candidates` ilk 5'ten tamamen çıktı; Top-3 isabet oranı `%100,0` korundu.)
- **SQLite:** `PRAGMA synchronous = NORMAL`, `temp_store = MEMORY`, `cache_size = -16000` ve migrasyon/toplu yazım sonrası `ANALYZE; PRAGMA optimize;` eklendi; etiketsiz sorgularda gereksiz `DISTINCT` kaldırıldı; `EXPLAIN QUERY PLAN` ile `idx_items_type_date` kullanımı doğrulandı.
- **OCR:** Alfa kanalı olmayan görsellerde ölçekleme öncesi tek kanallı gri tonlamaya geçildi, `BICUBIC`/`BILINEAR` yeniden örnekleme uygulandı ve `EasyOcrEngine.warm_up_async()` arka plan ısınması eklendi.
- **UI & rerun azaltma:** `search_page.py` içinde `count_by_type()` (4 sorgu → 1 sorgu), `get_ocr_results_for_items()` (N+1 eliminasyonu), `session_state` arama sonucu önbelleği ve `@st.fragment` sayfalama eklendi; `add_page.py` dinamik sekmeler (`on_change="rerun"`) ve 20 kayıtlık `ocr_preview_cache` üst sınırı ile güçlendirildi; `archive_page.py` içinde her rerun'da çalışan JSON/ZIP üretimi `@st.fragment` + tembel `data=lambda` indirme düğmelerine taşındı ve 10'arlı sayfalama + küçük resim eklendi.
- **Regresyon testi:** `pytest -m perf` (`tests/perf/test_perf_budgets.py`, 5/5 yeşil) eklendi; bütçe aşılırsa CI kırmızıya döner.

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
  - Hibrit (MiniLM + FTS5): **30/30 (%100,0)** (hedef ≥ %80) — Faz 12 optimizasyonları sonrası yeniden doğrulandı
  - TF-IDF yedek (word + char_wb 3–5 + FTS5): **29/30 (%96,7)**
