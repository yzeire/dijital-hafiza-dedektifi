# Dijital Hafıza Dedektifi — Yol Haritası (15 Faz)

> **Durum:** ✅ **15 / 15 Faz Tamamlandı (%100)** · **Sürüm:** [`v1.0.0`](https://github.com/yzeire/dijital-hafiza-dedektifi/releases/tag/v1.0.0) · **Son güncelleme:** 2026-12-27  
> Durum simgeleri: ⬜ Bekliyor · 🔄 Devam · ✅ Tamam.

---

## Durum Tablosu

| # | Faz | Gün | Sorumlu | Başlıca Çıktı / Kanıt | Durum |
|---|---|---|---|---|---|
| 01 | [Depo, GitHub ve Geliştirme Ortamı](docs/roadmap/faz-01-depo-ortam.md) | Gün 1 | Beyza | Python 3.12 ortamı, `ruff` + `pytest` + CI, `check_env.py` | ✅ Tamam |
| 02 | [Tasarım Sistemi ve Servis Sözleşmeleri](docs/roadmap/faz-02-tasarim-sozlesme.md) | Gün 1–2 | Melike | `DESIGN.md`, renk/tipografi token'ları, `Protocol` sözleşmeleri | ✅ Tamam |
| 03 | [Veritabanı Şeması ve Migrasyon](docs/roadmap/faz-03-veritabani.md) | Gün 3–4 | Melike | SQLite WAL + FTS5 (`0001_init.sql`), `migrate.py`, `fts.py` | ✅ Tamam |
| 04 | [CRUD Katmanı ve Güvenli Dosya Depolama](docs/roadmap/faz-04-crud-dosya.md) | Gün 5–6 | Melike | Repository'ler, `ItemsService`, EXIF temizliği, UUID4, `safe_path` | ✅ Tamam |
| 05 | [Streamlit İskeleti, Tema ve İçerik Ekleme Ekranı](docs/roadmap/faz-05-arayuz-iskelet.md) | Gün 5–8 | Melike | Çok sayfalı kabuk, tema CSS, bileşen kütüphanesi, `add_page.py` | ✅ Tamam |
| 06 | [OCR Hattı: Ön İşleme ve IOCREngine](docs/roadmap/faz-06-ocr-hatti.md) | Gün 3–8 | Beyza | `preprocess.py`, EasyOCR + Tesseract 5, `OcrService` (%100 sentetik) | ✅ Tamam |
| 07 | [Canlı OCR Önizleme ve Bağlantı Özeti](docs/roadmap/faz-07-ocr-onizleme-link.md) | Gün 8–9 | Beyza | Canlı OCR önizleme, SHA-256 önbellek, SSRF korumalı `link_fetcher.py` | ✅ Tamam |
| 08 | [Embedding Servisi ve İndeksleme](docs/roadmap/faz-08-embedding.md) | Gün 8–11 | Beyza | MiniLM-L12-v2 (384-D, çevrimdışı), `EmbeddingRepository`, `reindex_all.py` | ✅ Tamam |
| 09 | [Hibrit Arama Motoru ve TF-IDF Yedek](docs/roadmap/faz-09-hibrit-arama.md) | Gün 11–14 | Beyza | `VectorIndex`, Hibrit (0,75/0,25), TF-IDF yedek, `eval_top3.py` (%100 Top-3) | ✅ Tamam |
| 10 | [Arama Arayüzü, Sonuç Kartları, Filtreler ve Detay](docs/roadmap/faz-10-arama-arayuzu.md) | Gün 9–15 | Melike | `search_page.py`, vurgulama, tür/tarih/etiket filtreleri, detay modalı | ✅ Tamam |
| 11 | [Düzenleme, Gizlilik Paneli, JSON Dışa Aktarma ve Kalıcı Silme](docs/roadmap/faz-11-gizlilik-duzenleme.md) | Gün 15–18 | Melike | `archive_page.py`, JSON/ZIP dışa aktarma, `VACUUM` silme, KVKK paneli | ✅ Tamam |
| 12 | [Performans ve Hız Optimizasyonu](docs/roadmap/faz-12-performans.md) | Gün 17–18 | Beyza | Soğuk açılış 6,93→1,06 sn, contiguous vektör, `st.fragment`, `pytest -m perf` | ✅ Tamam |
| 13 | [Güvenlik Denetimi ve Sertleştirme](docs/roadmap/faz-13-guvenlik.md) | Gün 18–19 | Beyza | `SECURITY.md`, 30+ saldırı testi, `bandit`/`pip-audit` temiz, symlink/FTS sınırı | ✅ Tamam |
| 14 | [UX ve Front-End Tasarım Cilası](docs/roadmap/faz-14-ux-frontend-cila.md) | Gün 19–20 | Melike | Karşılama ekranı, erişilebilirlik, 1280/390 px doğrulama, pilot formları | ✅ Tamam |
| 15 | [Değerlendirme, Pilot Test, Dokümantasyon ve v1.0 Teslim](docs/roadmap/faz-15-degerlendirme-teslim.md) | Gün 19–21 | Beyza | `RESULTS.md`, `ARCHITECTURE.md`, `DEMO.md`, `sus_score.py`, `v1.0.0` yayını | ✅ Tamam |

---

## Kilometre Taşları
- ✅ **Gün 2 (Aşama 0):** Faz 02 sonu — onaylı tasarım sistemi + servis sözleşmeleri
- ✅ **Gün 14 (Aşama 1–4):** Faz 09–10 sonu — doğal dille arama yapan uçtan uca hibrit MVP
- ✅ **Gün 18 (Aşama 5):** Faz 11–12 sonu — gizlilik, dışa aktarma, kalıcı silme ve performans bütçeleri
- ✅ **Gün 21 (`v1.0.0` · Aşama 6):** Faz 13–15 sonu — güvenlik sertleştirmesi, değerlendirme, belgeler ve GitHub Release

---

## Ekip İş Bölümü (Eşit)
- **Beyza Betül Demir (8 / 8 faz — %100):** 01, 06, 07, 08, 09, 12, 13, 15 *(OCR, Embedding, Hibrit Arama, Performans, Güvenlik, Değerlendirme & Teslim)*
- **Melike Sude Tekin (7 / 7 faz — %100):** 02, 03, 04, 05, 10, 11, 14 *(Tasarım Sistemi, Veritabanı, CRUD, Arayüz, Gizlilik & UX Cilası)*

---

## Temel Belgeler
- [README.md](README.md) · [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/RESULTS.md](docs/RESULTS.md) · [docs/PERF.md](docs/PERF.md) · [docs/SECURITY.md](docs/SECURITY.md) · [docs/DEMO.md](docs/DEMO.md) · [docs/TECH-STACK.md](docs/TECH-STACK.md) · [CHANGELOG.md](CHANGELOG.md)
- Kapsam dışı fikirler (v1.0 sonrası): [docs/BACKLOG.md](docs/BACKLOG.md) · Kurallar: [AGENTS.md](AGENTS.md)
