# Sistem Mimarisi (`ARCHITECTURE.md`)

**Dijital Hafıza Dedektifi**, tek makinede (`127.0.0.1`) çalışan, katmanlı ve sözleşme tabanlı (`typing.Protocol`) bir Python + Streamlit uygulamasıdır.

---

## 1. Katmanlı Mimari

```mermaid
flowchart TD
    UI["Arayüz Katmanı — app/main.py, app/pages/, app/ui/"]
    CTR["Servis Konteyneri — app/core/container.py (@st.cache_resource)"]
    SVC["Servis Katmanı — app/services/"]
    CORE["Çekirdek Sözleşmeler & Modeller — app/core/"]
    DB["Veri Katmanı — app/db/ (SQLite WAL + FTS5 + BLOB)"]
    FS["Yerel Dosya Deposu — data/uploads/, data/thumbs/"]

    UI --> CTR
    CTR --> SVC
    UI --> CORE
    SVC --> CORE
    SVC --> DB
    SVC --> FS
```

### Katman Sorumlulukları
| Katman | Dizin | Sorumluluk | Yasaklar |
|---|---|---|---|
| **Arayüz (UI)** | `app/main.py`, `app/pages/`, `app/ui/` | Streamlit sayfaları, bileşen kütüphanesi, tema token'ları, `@st.fragment` / `session_state` | Doğrudan SQL veya ML model çağrısı yok |
| **Servisler** | `app/services/` | İş kuralları (`ItemsService`), OCR (`OcrService`, EasyOCR/Tesseract), embedding (`SentenceTransformerEmbedder`), arama (`HybridSearchEngine`, `TfidfSearchEngine`, `VectorIndex`), güvenli dosya (`storage.py`), SSRF korumalı link çekme (`link_fetcher.py`), dışa aktarma (`export.py`) | Streamlit UI bağımlılığı yok |
| **Veri (DB)** | `app/db/` | SQLite bağlantısı (WAL, `busy_timeout`, `ANALYZE`), sürümlü migrasyonlar (`0001_init.sql`), FTS5 temizleme/indeksleme, N+1'siz repository sınıfları | İş kuralı / UI yok |
| **Çekirdek** | `app/core/` | Sabitler (`config.py`), `frozen` veri modelleri (`models.py`), `IOCREngine` / `IEmbedder` / `ISearchEngine` protokolleri (`contracts.py`), Türkçe metin normalizasyonu (`text.py`), özel istisnalar (`exceptions.py`) | Ağır harici bağımlılık yok |

---

## 2. Veri Akışı

### A. İçerik Ekleme ve İndeksleme Akışı
```mermaid
sequenceDiagram
    participant U as Kullanıcı (Tarayıcı)
    participant UI as add_page.py
    participant OCR as OcrService
    participant ITM as ItemsService
    participant DB as SQLite (WAL + FTS5)
    participant EMB as MiniLM Embedder

    U->>UI: Ekran görüntüsü seçer (PNG/JPG/WEBP ≤ 10 MB)
    UI->>OCR: Görsel ön işleme + EasyOCR (yedek: Tesseract)
    OCR-->>UI: Düzenlenebilir OCR metni + güven rozeti
    U->>UI: Başlık/not/etiket girer ve Kaydet'e basar
    UI->>ITM: add_screenshot(...)
    ITM->>ITM: validate_image + EXIF temizliği + UUID4 + 320px küçük resim
    ITM->>DB: Tek transaction: memory_items + ocr_extractions + tags + FTS5
    ITM->>EMB: 384-D L2-normalize float32 vektör üret
    ITM->>DB: item_embeddings BLOB kaydı
```

### B. Hibrit Arama ve Otomatik TF-IDF Yedek Akışı
```mermaid
flowchart LR
    Q["Doğal Türkçe Sorgu"] --> CLEAN["Temizleme & Tarih İpucu (query.py)"]
    CLEAN --> SQL["SQLite Ön Filtre (Tür / Tarih / Etiket)"]
    SQL --> CAND["Aday item_id Kümesi"]
    CAND --> CHECK{"MiniLM & Vektör Hazır mı?"}
    CHECK -- Evet --> VEC["VectorIndex (N×384 contiguous float32 @ q + argpartition)"]
    CHECK -- Evet --> FTS["SQLite FTS5 BM25 (LIMIT ?)"]
    VEC --> MIX["Hibrit Skor: 0.75×Anlamsal + 0.25×FTS5 (+tarih bonusu)"]
    FTS --> MIX
    CHECK -- Hayır --> TFIDF["TfidfSearchEngine (word 1-2 + char_wb 3-5 + FTS5)"]
    MIX --> PAGE["Sayfalama (10'ar) + Toplu OCR/Etiket Yükleme + Snippet"]
    TFIDF --> PAGE
```

---

## 3. Veritabanı Şeması Özeti (`app/db/migrations/0001_init.sql`)
- **`memory_items`:** Kayıt ana tablosu (`item_type`, `title`, `content_text`, `source_url`, `file_path`, `user_note`, `record_date`, `created_at`, `updated_at`). `idx_items_type_date` indeksiyle ön filtre hızlandırılır.
- **`ocr_extractions`:** `item_id` ile 1:1 bağlı OCR metni, motor adı, dil ve güven skoru (`ON DELETE CASCADE`).
- **`tags` & `item_tags`:** Çoka-çok normalize etiket ilişkisi (`idx_tags_name`).
- **`item_embeddings`:** `(item_id, model_name)` bileşik anahtarlı 384-D `float32` BLOB vektör ve `text_hash` (değişmeyen metin tekrar hesaplanmaz).
- **`memory_fts`:** SQLite FTS5 sanal tablosu (`title`, `content_text`, `user_note`, `ocr_text`).

## 4. Performans ve Güvenlik Tasarım Kararları
- **Tembel yükleme:** `container.py` ve `tfidf.py` ağır kütüphaneleri başlangıçta değil ilk kullanımda yükler → modelsiz soğuk açılış **~1,06 sn**.
- **Önbellek ve sürümleme:** `ServiceContainer` `@st.cache_resource` ile tek sefer oluşturulur; `VectorIndex` ve `TfidfSearchEngine` veritabanı imzası (`COUNT`, `MAX(updated_at)`) değiştiğinde otomatik yenilenir.
- **Güvenlik sınırları:** Tüm SQL `?` parametreli, tüm HTML `html.escape()` ile kaçışlı, dosya yolları `safe_path()` korumalı, dış ağ yalnızca SSRF filtreli link özetinde açıktır ([docs/SECURITY.md](SECURITY.md)).
