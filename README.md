# Dijital Hafıza Dedektifi

Ekran görüntülerini, notları ve bağlantıları dosya adını hatırlamadan, **günlük konuşma diliyle** bulan %100 yerel prototip.
Python 3.12 · Streamlit · SQLite (FTS5) · EasyOCR/Tesseract · MiniLM-L12-v2.

## Yol Haritası (15 Faz)

Durum: ⬜ Bekliyor · 🔄 Devam · ✅ Tamam · **Aktif faz:** Faz 02

| # | Faz | Gün | Sorumlu | Durum |
|---|---|---|---|---|
| 01 | [Depo, GitHub ve Geliştirme Ortamı](docs/roadmap/faz-01-depo-ortam.md) | Gün 1 | Beyza | ✅ Tamam |
| 02 | [Tasarım Sistemi ve Servis Sözleşmeleri](docs/roadmap/faz-02-tasarim-sozlesme.md) | Gün 1–2 | Melike | ⬜ Bekliyor |
| 03 | [Veritabanı Şeması ve Migrasyon](docs/roadmap/faz-03-veritabani.md) | Gün 3–4 | Melike | ⬜ Bekliyor |
| 04 | [CRUD Katmanı ve Güvenli Dosya Depolama](docs/roadmap/faz-04-crud-dosya.md) | Gün 5–6 | Melike | ⬜ Bekliyor |
| 05 | [Streamlit İskeleti, Tema ve İçerik Ekleme Ekranı](docs/roadmap/faz-05-arayuz-iskelet.md) | Gün 5–8 | Melike | ⬜ Bekliyor |
| 06 | [OCR Hattı: Ön İşleme ve IOCREngine](docs/roadmap/faz-06-ocr-hatti.md) | Gün 3–8 | Beyza | ⬜ Bekliyor |
| 07 | [Canlı OCR Önizleme ve Bağlantı Özeti](docs/roadmap/faz-07-ocr-onizleme-link.md) | Gün 8–9 | Beyza | ⬜ Bekliyor |
| 08 | [Embedding Servisi ve İndeksleme](docs/roadmap/faz-08-embedding.md) | Gün 8–11 | Beyza | ⬜ Bekliyor |
| 09 | [Hibrit Arama Motoru ve TF-IDF Yedek](docs/roadmap/faz-09-hibrit-arama.md) | Gün 11–14 | Beyza | ⬜ Bekliyor |
| 10 | [Arama Arayüzü, Sonuç Kartları, Filtreler ve Detay](docs/roadmap/faz-10-arama-arayuzu.md) | Gün 9–15 | Melike | ⬜ Bekliyor |
| 11 | [Düzenleme, Gizlilik Paneli, JSON Dışa Aktarma ve Kalıcı Silme](docs/roadmap/faz-11-gizlilik-duzenleme.md) | Gün 15–18 | Melike | ⬜ Bekliyor |
| 12 | [Performans ve Hız Optimizasyonu](docs/roadmap/faz-12-performans.md) | Gün 17–18 | Beyza | ⬜ Bekliyor |
| 13 | [Güvenlik Denetimi ve Sertleştirme](docs/roadmap/faz-13-guvenlik.md) | Gün 18–19 | Beyza | ⬜ Bekliyor |
| 14 | [UX ve Front-End Tasarım Cilası](docs/roadmap/faz-14-ux-frontend-cila.md) | Gün 19–20 | Melike | ⬜ Bekliyor |
| 15 | [Değerlendirme, Pilot Test, Dokümantasyon ve v1.0 Teslim](docs/roadmap/faz-15-degerlendirme-teslim.md) | Gün 19–21 | Beyza | ⬜ Bekliyor |

**İş bölümü (eşit):**
- **Beyza Betül Demir** *(OCR, embedding, hibrit arama, performans, güvenlik, değerlendirme)*: Faz 01, 06, 07, 08, 09, 12, 13, 15
- **Melike Sude Tekin** *(tasarım sistemi, veritabanı, CRUD, arayüz, gizlilik, UX)*: Faz 02, 03, 04, 05, 10, 11, 14

**Kilometre taşları:**
- **Gün 2:** Faz 02 sonu — onaylı tasarım sistemi + servis sözleşmeleri
- **Gün 14 (`v0.1.0-mvp`):** Faz 10 sonu — doğal dille arama yapan uçtan uca MVP
- **Gün 18:** Faz 11 sonu — gizlilik, JSON dışa aktarma, kalıcı silme
- **Gün 21 (`v1.0.0`):** Faz 15 sonu — ölçümler, pilot test, dokümantasyon ve teslim

Detaylı yol haritası: [docs/roadmap/ROADMAP.md](docs/roadmap/ROADMAP.md) · Teknoloji yığını: [docs/TECH-STACK.md](docs/TECH-STACK.md) · Kurallar: [AGENTS.md](AGENTS.md)

## Kurulum ve Çalıştırma
```bash
python3.12 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dev.txt
python scripts/check_env.py
streamlit run app/main.py
```
Tesseract 5 (`tur` + `eng`) sistem paketi olarak kurulu olmalı. Ayrıntı: [docs/TECH-STACK.md](docs/TECH-STACK.md).

## Ekip
Beyza Betül Demir · Melike Sude Tekin
