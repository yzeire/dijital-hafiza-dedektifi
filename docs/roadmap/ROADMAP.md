# Dijital Hafıza Dedektifi — Yol Haritası (15 Faz)
> **AI ajanı için:** Bu dosyada yalnızca aşağıdaki **durum tablosunu** oku. Sonra YALNIZCA aktif fazın dosyasını aç.
> Diğer faz dosyalarını açma (bağlam şişmesi). Durum simgeleri: ⬜ Bekliyor · 🔄 Devam · ✅ Tamam.

## Durum tablosu
| # | Faz (dosya) | Gün | Sorumlu | Durum |
|---|---|---|---|---|
| 01 | [Depo, GitHub ve Geliştirme Ortamı](faz-01-depo-ortam.md) | Gün 1 | Beyza & Melike | ⬜ Bekliyor |
| 02 | [Tasarım Sistemi ve Servis Sözleşmeleri](faz-02-tasarim-sozlesme.md) | Gün 1–2 | Beyza & Melike | ⬜ Bekliyor |
| 03 | [Veritabanı Şeması ve Migrasyon](faz-03-veritabani.md) | Gün 3–4 | Melike | ⬜ Bekliyor |
| 04 | [CRUD Katmanı ve Güvenli Dosya Depolama](faz-04-crud-dosya.md) | Gün 5–6 | Melike | ⬜ Bekliyor |
| 05 | [Streamlit İskeleti, Tema ve İçerik Ekleme Ekranı](faz-05-arayuz-iskelet.md) | Gün 5–8 | Melike | ⬜ Bekliyor |
| 06 | [OCR Hattı: Ön İşleme ve IOCREngine](faz-06-ocr-hatti.md) | Gün 3–8 | Beyza | ⬜ Bekliyor |
| 07 | [Canlı OCR Önizleme ve Bağlantı Özeti](faz-07-ocr-onizleme-link.md) | Gün 8–9 | Beyza & Melike | ⬜ Bekliyor |
| 08 | [Embedding Servisi ve İndeksleme](faz-08-embedding.md) | Gün 8–11 | Beyza | ⬜ Bekliyor |
| 09 | [Hibrit Arama Motoru ve TF-IDF Yedek](faz-09-hibrit-arama.md) | Gün 11–14 | Beyza | ⬜ Bekliyor |
| 10 | [Arama Arayüzü, Sonuç Kartları, Filtreler ve Detay](faz-10-arama-arayuzu.md) | Gün 9–15 | Melike | ⬜ Bekliyor |
| 11 | [Düzenleme, Gizlilik Paneli, JSON Dışa Aktarma ve Kalıcı Silme](faz-11-gizlilik-duzenleme.md) | Gün 15–18 | Beyza & Melike | ⬜ Bekliyor |
| 12 | [Performans ve Hız Optimizasyonu](faz-12-performans.md) | Gün 17–18 | Beyza & Melike | ⬜ Bekliyor |
| 13 | [Güvenlik Denetimi ve Sertleştirme](faz-13-guvenlik.md) | Gün 18–19 | Beyza & Melike | ⬜ Bekliyor |
| 14 | [UX ve Front-End Tasarım Cilası](faz-14-ux-frontend-cila.md) | Gün 19–20 | Melike (Beyza destek) | ⬜ Bekliyor |
| 15 | [Değerlendirme, Pilot Test, Dokümantasyon ve v1.0 Teslim](faz-15-degerlendirme-teslim.md) | Gün 19–21 | Beyza & Melike | ⬜ Bekliyor |

**Aktif faz:** Faz 01 · **Son güncelleme:** (faz bitince tarih yaz)

## Kilometre taşları
- **Gün 2:** Faz 02 sonu — onaylı tasarım sistemi + servis sözleşmeleri (rapor Aşama 0)
- **Gün 14 (v0.1.0-mvp):** Faz 10 sonu — doğal dille arama yapan uçtan uca MVP (rapor Aşama 1–4)
- **Gün 18:** Faz 11 sonu — gizlilik/dışa aktarma/silme tamam (rapor Aşama 5)
- **Gün 21 (v1.0.0):** Faz 15 sonu — ölçümler, belgeler, yayın (rapor Aşama 6)

## Rapor aşamaları ↔ fazlar
| Rapor aşaması (Tablo 8.1) | Fazlar |
|---|---|
| Aşama 0 — gereksinim, mockup, ER, servis sözleşmesi | 01, 02 |
| Aşama 1 — SQLite + CRUD + içerik ekleme ekranı | 03, 04, 05 |
| Aşama 2 — OCR hattı + canlı önizleme | 06, 07 |
| Aşama 3 — embedding + hibrit arama + TF-IDF | 08, 09 |
| Aşama 4 — arama arayüzü, filtreler, detay | 10 |
| Aşama 5 — gizlilik, dışa aktarma, silme, optimizasyon | 11, 12 |
| Aşama 6 — testler, SUS pilot, dokümantasyon, teslim | 13, 14, 15 |

Paralel çalışma: Beyza (OCR/arama) Faz 06 → 08 → 09; Melike (DB/UI) Faz 03 → 04 → 05 → 10. Faz 07 ve 11'de birlikte çalışılır.
Bağımlılık notu: Faz 05 ve 06 sahte (fake) servislerle bağımsız ilerleyebilir (Faz 02 sözleşmeleri sayesinde).

## Her fazın standart bölümleri
Hedef · TODO (`- [ ]`) · **Dört İlke kontrolü** (Güvenlik, Performans ve Hız, UX, Front-End Tasarım Kalitesi) · Bitti sayılır (DoD) · Git.

## Dört ilke (özet — detay `.cursor/rules/` ve `.agent/rules/`)
1. **Güvenlik** — yalnız yerel, parametreli SQL, yükleme/SSRF/XSS koruması, sır Git'e girmez.
2. **Performans ve Hız** — hibrit < 500 ms, TF-IDF < 250 ms, OCR < 4 sn, tek seferlik model yükleme, ölç-sonra-optimize et.
3. **Kullanıcı Deneyimi** — 4 durum (yükleniyor/başarı/hata/boş), sade Türkçe, yıkıcı eylemde onay, erişilebilirlik, SUS ≥ 80.
4. **Front-End Tasarım Kalitesi** — token'lar, bileşen kütüphanesi, mockup'a sadakat, 1280/390 px ekran görüntüsüyle doğrulama.

## Teknoloji
Kesin sürümler: [`../TECH-STACK.md`](../TECH-STACK.md). Kapsam dışı: AGENTS.md §4.
