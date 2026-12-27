# Değerlendirme ve Test Sonuçları (`RESULTS.md`)

Bu belge, proje raporunun **Bölüm 10 (Tablo 10.1)** başarı ölçütlerine karşı **Dijital Hafıza Dedektifi v1.0.0** prototipinin ölçülen sayısal sonuçlarını, sapmaları ve kullanıcı testi hazırlığını belgeler.

---

## 1. Final Rapor Özeti — Tablo 10.1 (Bölüm 10'a Konacak Tablo)

| # | Başarı Ölçütü (Tablo 10.1) | Hedef | Ölçülen Sonuç (v1.0.0) | Durum | Yöntem / Kanıt |
|---|---|---|---|---|---|
| 1 | **Anlamsal arama Top-3 isabeti** (30 Türkçe doğal dil sorgusu) | ≥ %80 | **Hibrit: %100,0 (30/30)** · TF-IDF yedek: **%96,7 (29/30)** | ✅ Hedef aşıldı | `scripts/eval_top3.py`, `tests/eval/queries_tr.json` |
| 2 | **OCR karakter doğruluğu ve hızı** | ≥ %88 · < 4 sn/görsel | **%100,0 doğruluk** · **2,29 sn/görsel** (5 sentetik görsel, Tesseract 5) | ✅ Sentetik sette aşıldı *(bkz. §2.2)* | `scripts/ocr_eval.py`, `docs/PERF.md` |
| 3 | **Arama hızı (500 kayıt)** | Hibrit < 500 ms · TF-IDF < 250 ms · Vektör < 10 ms | Hibrit p50 **86,57 ms** / p95 **128,53 ms** · TF-IDF p50 **13,97 ms** / p95 **29,19 ms** · Vektör p50 **0,324 ms** / p95 **2,395 ms** · Soğuk açılış **1,06 sn** | ✅ Tüm bütçeler sağlandı | `scripts/bench.py`, `pytest -m perf`, `docs/PERF.md` |
| 4 | **Pilot görev süresi azalımı** (klasik galeri/klasör taramasına göre, 10–15 kişi) | ≥ %40 azalma | **Ölçüm şablonu ve hesaplayıcı hazır** (`docs/pilot/PILOT-SONUCLARI-SABLON.csv`, `scripts/sus_score.py`) — gerçek insan verisi ekip tarafından doldurulacak | ⏳ İnsan pilotu bekleniyor *(bkz. §2.4)* | `docs/pilot/GOREV-LISTESI.md` |
| 5 | **Kullanılabilirlik (SUS skoru)** (10 maddelik anket) | Ortalama ≥ 80 | **Form ve otomatik hesaplayıcı hazır** (`docs/pilot/SUS-FORMU.md`, `scripts/sus_score.py`) — pilot verisi girildiğinde hesaplanır | ⏳ İnsan pilotu bekleniyor *(bkz. §2.4)* | `scripts/sus_score.py`, `tests/unit/test_sus_score.py` |

---

## 2. Ölçüt Bazlı Ayrıntılı Bulgular

### 2.1. Anlamsal ve Hibrit Arama (`scripts/eval_top3.py`)
- **Test seti:** 50 sentetik kayıt (ekran görüntüsü, not, bağlantı) + 30 günlük konuşma dili Türkçe sorgu (`tests/eval/queries_tr.json`).
- **Model:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384-D, L2-normalize `float32`, çevrimdışı `HF_HUB_OFFLINE=1`).
- **Sonuçlar:**
  - **Hibrit (0,75 MiniLM + 0,25 FTS5 BM25):** **30/30 (%100,0)** Top-3 isabet.
  - **TF-IDF yedek (`word 1–2` + `char_wb 3–5` + FTS5):** **29/30 (%96,7)** Top-3 isabet.
- **Yanlış sonuç analizi (TF-IDF — 1 kaçırılan sorgu):**
  - *Sorgu #1:* `"geçen ay arkadaşımın önerdiği uygun fiyatlı kafe"` → TF-IDF modunda kelime örtüşmesi yüksek olan `"ders"` etiketli sentetik notlar ilk 3'e girdi; ancak hibrit anlamsal mod `"uygun fiyatlı kafe"` anlamını doğrudan yakalayıp doğru `"kafe"` kaydını 1. sıraya taşıdı. Bu bulgu, hibrit mimarinin yalnızca kelime tabanlı aramaya göre anlamsal üstünlüğünü doğrular.

### 2.2. OCR Doğruluğu ve Hızı (`scripts/ocr_eval.py`)
- **Sentetik 5 görsellik set (Tesseract 5, `tur+eng`, ön işleme etkin):**
  - `kafe_acik_tema.png`: %100,0 · 4,67 sn (ilk soğuk çağrı) · güven %95,8
  - `kitap_koyu_tema.png`: %100,0 · 1,97 sn · güven %96,0
  - `toplanti_kucuk_punto.png`: %100,0 · 1,83 sn · güven %94,3
  - `cok_satirli_not.png`: %100,0 · 1,55 sn · güven %95,9
  - `ingilizce_teknik.png`: %100,0 · 1,44 sn · güven %93,5
  - **Ortalama:** **%100,0** karakter doğruluğu (hedef ≥ %88) · **2,29 sn/görsel** (hedef < 4,00 sn).
- **Dürüst sapma notu:** Depo gizlilik kuralı gereği gerçek kişisel ekran görüntüleri Git'e alınmamıştır. 20 görsellik genişletilmiş değerlendirme (15 ek izinli gerçek örnek) ekip üyelerinin yerel makinelerinde `scripts/ocr_eval.py` ile tamamlanıp raporun son sürümüne eklenecektir.

### 2.3. Performans ve Ölçeklenebilirlik (`scripts/bench.py`, `docs/PERF.md`)
| Ölçüt | Hedef | Faz 09 (Önce) | Faz 12–15 (Sonra) |
|---|---|---|---|
| Soğuk açılış (modelsiz) | < 3000 ms | 6925,08 ms | **1064,78 ms** (6,5× hızlı) |
| İlk arama (gerçek MiniLM yükü dahil) | Spinner ile görünür | — | **2851,03 ms** (~2,85 sn) |
| Vektör benzerliği 500×384 (p50 / p95) | < 10 ms | 1,228 / 3,980 ms | **0,324 / 2,395 ms** |
| Vektör benzerliği 2000×384 (p50 / p95) | < 10 ms | 7,839 / 13,619 ms | **1,815 / 3,729 ms** |
| Hibrit arama 500 kayıt (gerçek MiniLM, p50 / p95) | < 500 ms | 86,57 / 128,53 ms | **86,57 / 128,53 ms** |
| Hibrit arama 2000 kayıt (motor hattı, p50 / p95) | < 500 ms | 30,77 / 51,29 ms | **22,47 / 45,66 ms** |
| TF-IDF yedek 500 / 2000 kayıt (p95) | < 250 ms | 57,04 / 38,54 ms | **29,19 / 33,37 ms** |
| Bellek RSS (modelsiz 500 / 2000 kayıt) | Makul | 119,46 / 133,09 MB | **118,12 / 131,10 MB** |
| Bellek RSS (gerçek MiniLM + PyTorch yüklü) | Makul | — | **1824,21 MB** |

### 2.4. Pilot Kullanıcı Testi ve SUS Hazırlığı
- **Görev listesi:** [docs/pilot/GOREV-LISTESI.md](pilot/GOREV-LISTESI.md) (5 temel senaryo).
- **SUS anketi:** [docs/pilot/SUS-FORMU.md](pilot/SUS-FORMU.md) (10 madde, Brooke 1996 puanlama formülü).
- **Veri şablonu & hesaplayıcı:** [docs/pilot/PILOT-SONUCLARI-SABLON.csv](pilot/PILOT-SONUCLARI-SABLON.csv) doldurulduktan sonra tek komutla özet alınır:
  ```bash
  python scripts/sus_score.py --csv docs/pilot/PILOT-SONUCLARI-SABLON.csv
  ```
- **Dürüst sapma notu:** Gerçek katılımcı verisi uydurulmamıştır; 10–15 kişilik pilot oturumları ekip tarafından tamamlandığında elde edilen ortalama SUS ve süre azalımı yüzdesi bu tabloya işlenecektir.

---

## 3. Güvenlik ve Kalite Doğrulama Özeti
- **Otomatik testler:** `pytest -m "not slow"` → **135+ test yeşil** (birim + entegrasyon + 30+ saldırı testi + 5 performans regresyon testi).
- **Statik analiz:** `ruff check .` (E/F/I/B/S/UP), `ruff format --check .`, `bandit -r app -ll` (0 bulgu), `pip-audit -r requirements.txt --ignore-vuln CVE-2026-137940` (temiz).
- **Temiz klon kurulum provası:** Boş dizine `git clone` → doğrulama → `pytest` → sentetik demo duman testi başarıyla doğrulandı.

## 4. Bilinen İyileştirme Fırsatları (Pilot Geri Beslemesi İçin)
- İlk anlamsal aramada PyTorch + MiniLM yüklemesi ~2,85 sn sürer ve ~1,8 GB RAM tüketir (model hazır değilken kullanıcı anlık TF-IDF yedeğiyle kesintisiz devam edebilir).
- Yazısız fotoğraflar (ör. yalnızca manzara/ürün) OCR metni üretmediğinden kullanıcı başlık/ipucu notu eklemelidir; v2 için CLIP desteği [docs/BACKLOG.md](BACKLOG.md)'ye alınmıştır.
