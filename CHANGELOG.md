# Değişiklik Günlüğü (`CHANGELOG.md`)

Tüm önemli değişiklikler bu dosyada belgelenir. Biçim [Keep a Changelog](https://keepachangelog.com/) ve SemVer kurallarına uygundur.

---

## [1.0.0] — 2026-12-27

İlk kararlı yerel prototip sürümü (15 fazın tamamı tamamlandı).

### Eklenenler
- **Temel Altyapı ve Tasarım Sistemi (Faz 01–02):** Python 3.12 ortamı, CI hattı (`ruff`, `pytest`, `bandit`, `pip-audit`), indigo/kehribar/adaçayı tasarım token'ları, bileşen kütüphanesi ve servis sözleşmeleri (`IOCREngine`, `IEmbedder`, `ISearchEngine`).
- **Veritabanı ve Güvenli Depolama (Faz 03–04):** SQLite WAL + FTS5 şeması, sürümlü migrasyonlar, N+1'siz repository katmanı, UUID4 dosya adlandırma, EXIF/GPS temizliği, 320 px küçük resim üretimi ve `safe_path()` path traversal koruması.
- **Çok Sayfalı Streamlit Arayüzü (Faz 05, 10, 11, 14):** *Ara*, *İçerik Ekle*, *Arşiv & Gizlilik* sayfaları; sonuç kartları, vurgulama, tür/tarih/etiket filtreleri, detay modalı, kayıt düzenleme, JSON/ZIP dışa aktarma, kalıcı silme (`VACUUM`), KVKK aydınlatma paneli, ilk kullanım karşılama ekranı ve erişilebilirlik iyileştirmeleri.
- **OCR Hattı ve Canlı Önizleme (Faz 06–07):** Bellek içi görsel ön işleme (gri tonlama, koyu tema ters çevirme, otomatik kontrast, keskinleştirme), EasyOCR + Tesseract 5 otomatik yedekleme, canlı OCR önizleme, SHA-256 sonuç önbelleği ve SSRF korumalı web bağlantısı özet çekici.
- **Anlamsal Embedding ve Hibrit Arama (Faz 08–09):** `paraphrase-multilingual-MiniLM-L12-v2` (384-D, L2-normalize `float32`, sabit commit `revision`, çevrimdışı mod), toplu `scripts/reindex_all.py`, bellek içi `VectorIndex`, 0,75 anlamsal + 0,25 FTS5 BM25 hibrit skorlama, otomatik TF-IDF yedeği ve 30 Türkçe sorguluk `scripts/eval_top3.py`.
- **Performans Optimizasyonu (Faz 12):** Tembel importlarla soğuk açılış 6,93 sn → 1,06 sn; C-bitişik `float32` matris ve O(N) `np.argpartition` aday dilimleme; SQLite `ANALYZE` ve `PRAGMA` ayarları; `@st.fragment` sayfalama, dinamik sekmeler, tembel JSON/ZIP dışa aktarma ve `pytest -m perf` regresyon testleri.
- **Güvenlik Sertleştirmesi (Faz 13):** `docs/SECURITY.md` STRIDE-lite tehdit modeli ve ağ envanteri, 30+ saldırı testi (`tests/security/test_security_attacks.py`), symlink reddi, `0o700` veri dizini, FTS5 uzun sorgu sınırı ve üretim modunda stack trace gizleme (`showErrorDetails = "none"`).
- **Değerlendirme ve Teslim (Faz 15):** `scripts/sus_score.py` hesaplayıcı, pilot sonuç şablonu, `docs/ARCHITECTURE.md`, `docs/RESULTS.md`, `docs/DEMO.md` ve kapsamlı `README.md`.

### Bilinen Sınırlamalar
- Otomatik galeri/disk taraması yapılmaz (yerel gizlilik ilkesi).
- Yalnızca PNG/JPG/WEBP ekran görüntüsü, kısa not ve web bağlantısı desteklenir.
- Yerel veritabanı ve görseller uygulama katmanında şifrelenmez (işletim sistemi disk şifrelemesine güvenilir).
- `Pillow CVE-2026-137940` için upstream yama beklenmektedir (gerekçeli CI istisnası ve sıkı `validate_image()` koruması mevcuttur).

### Sonraki Adımlar (v1.0 Sonrası — `docs/BACKLOG.md`)
- PDF, Word, sesli not ve video transkript desteği
- Yazısız fotoğraflar için CLIP tabanlı görsel-anlamsal arama
- Otomatik etiket önerisi
- Uçtan uca şifreli isteğe bağlı cihazlar arası senkronizasyon
- Tarayıcı eklentisiyle tek tıkla sayfa kaydetme
