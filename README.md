# Dijital Hafıza Dedektifi

> Ekran görüntülerini, kısa notları ve web bağlantılarını dosya adını hatırlamadan, **günlük konuşma diliyle** bulan **%100 yerel ve çevrimdışı** kişisel hafıza asistanı.

[![Python 3.12](https://img.shields.io/badge/Python-3.12-2D2A5E)](docs/TECH-STACK.md)
[![Streamlit 1.68](https://img.shields.io/badge/Streamlit-1.68-D96B27)](docs/TECH-STACK.md)
[![Yerel & Gizli](https://img.shields.io/badge/Gizlilik-%25100%20Yerel-1D7A5F)](docs/SECURITY.md)

---

## Ne Yapar?
- **3 Tür İçerik Tek Hafızada:** Ekran görüntüsü (PNG/JPG/WEBP), kısa not ve web bağlantısı ekleyin; etiket ve tarihle düzenleyin.
- **Canlı OCR Önizleme:** Yüklenen ekran görüntülerindeki Türkçe/İngilizce yazıları EasyOCR (ve yedek Tesseract 5) ile otomatik çıkarır; kaydetmeden önce düzenleyebilirsiniz.
- **Günlük Dille Hibrit Arama:** *"Geçen ay arkadaşımın önerdiği uygun fiyatlı kafe"* gibi doğal Türkçe cümleleri 384-D çok dilli anlamsal vektör (`paraphrase-multilingual-MiniLM-L12-v2`) + SQLite FTS5 BM25 ile arar. Model yoksa kesintisiz **TF-IDF yedeğine** düşer.
- **%100 Yerel Gizlilik (KVKK 6698):** Yalnızca `127.0.0.1` üzerinde çalışır. Otomatik galeri/disk taraması, bulut hesabı veya telemetri yoktur. Tüm verinizi tek tıkla **JSON/ZIP** olarak dışa aktarabilir veya `VACUUM` ile kalıcı olarak silebilirsiniz.

---

## Ekran Görüntüleri

| Ana Sayfa (Noir Dedektif Paneli — 1280 px) | İçerik Ekleme ve Canlı OCR Önizleme |
|---|---|
| ![Ana Sayfa](docs/screens/v1-home-desktop.png) | ![İçerik Ekleme ve OCR](docs/screens/v1-add-desktop.png) |

| Doğal Dille Arama ve Filtreleme | Kişisel Arşiv, Detay ve Gizlilik Paneli |
|---|---|
| ![Arama Ekranı](docs/screens/v1-search-desktop.png) | ![Arşiv ve Gizlilik](docs/screens/v1-archive-desktop.png) |

---

## Kurulum (5 Komut)

**Ön koşul:** Python 3.12 ve (yedek OCR için önerilen) Tesseract 5 (`tur+eng` dil paketleriyle).

```bash
python3.12 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dev.txt
python scripts/check_env.py
streamlit run app/main.py
```

Tarayıcıda **`http://127.0.0.1:8501`** adresinden açılır.

---

## Kullanım
1. **İçerik Ekle:** Ekran görüntüsü yükleyin (OCR otomatik çalışır, metni düzenleyebilirsiniz), kısa not yazın veya web bağlantısı için **"Özeti Çek"** düğmesini kullanın.
2. **Ara:** Ana ekranda hatırladığınız günlük ipucunu yazın; sol menüden içerik türü, tarih aralığı, etiket ve arama modu (Anlamsal Hibrit / Hızlı Kelime) ile daraltın.
3. **Arşiv & Gizlilik:** Kayıtları düzenleyin, JSON veya görsellerle ZIP olarak dışa aktarın ya da tekil/toplu kalıcı silme yapın.
4. **Demo Senaryosu:** 3 dakikalık sunum akışı için [docs/DEMO.md](docs/DEMO.md) dosyasına bakın.

---

## Değerlendirme Özeti (v1.0.0)
| Ölçüt (Rapor Tablo 10.1) | Hedef | Ölçülen | Durum |
|---|---|---|---|
| Anlamsal arama Top-3 (30 Türkçe sorgu) | ≥ %80 | **%100,0** (30/30) · TF-IDF: %96,7 | ✅ |
| OCR doğruluğu ve hızı (sentetik set) | ≥ %88 · < 4 sn | **%100,0** · **2,29 sn/görsel** | ✅ |
| Hibrit arama (500 kayıt, gerçek MiniLM) | < 500 ms | p50 **86,57 ms** · p95 **128,53 ms** | ✅ |
| TF-IDF yedek arama (500 kayıt) | < 250 ms | p50 **13,97 ms** · p95 **29,19 ms** | ✅ |
| Soğuk açılış (modelsiz) | < 3 sn | **1,06 sn** | ✅ |
| Güvenlik taraması (`bandit` + `pip-audit`) | 0 yüksek bulgu | **0 bulgu** · 30+ saldırı testi yeşil | ✅ |

Ayrıntılı sonuçlar ve pilot/SUS şablonları: [docs/RESULTS.md](docs/RESULTS.md).

---

## Bilinen Sınırlar (Kapsam Dışı)
- Otomatik telefon galerisi / disk taraması yapılmaz (bilinçli gizlilik kararı).
- PDF, Word, ses veya video dosyaları işlenmez; yalnızca PNG/JPG/WEBP, metin notu ve web bağlantısı desteklenir.
- El yazısı veya yazısız fotoğraflarda nesne/yüz tanıma (CLIP) v1.0 kapsamı dışındadır.
- Bulut hesabı / çoklu cihaz senkronizasyonu yoktur. Gelecek fikirler: [docs/BACKLOG.md](docs/BACKLOG.md).

---

## Gizlilik ve Güvenlik
- Yalnızca `127.0.0.1` dinler; XSRF ve CORS açık, telemetri kapalı (`gatherUsageStats = false`), üretimde stack trace gizlidir.
- Yüklenen görsellerde EXIF/GPS verisi silinir, dosya adı UUID4 olur, `data/` klasörü asla Git'e girmez.
- Bağlantı özeti çekme yalnızca kullanıcının isteğiyle çalışır ve SSRF (loopback, özel ağ, `169.254.169.254`, `file://`, yönlendirme) engellidir.
- Ayrıntılı tehdit modeli: [docs/SECURITY.md](docs/SECURITY.md).

---

## Belgeler
- [ROADMAP.md](ROADMAP.md) — 15 fazlık yol haritası (tümü tamamlandı)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — Katmanlı mimari ve veri akışı
- [docs/RESULTS.md](docs/RESULTS.md) — Değerlendirme sonuçları ve final rapor tablosu
- [docs/PERF.md](docs/PERF.md) — Performans bütçeleri, `cProfile` ve önce/sonra ölçümleri
- [docs/SECURITY.md](docs/SECURITY.md) — STRIDE-lite tehdit modeli ve ağ envanteri
- [docs/DEMO.md](docs/DEMO.md) — 3 dakikalık canlı demo senaryosu
- [docs/TECH-STACK.md](docs/TECH-STACK.md) — Sabitlenmiş teknoloji sürümleri
- [CHANGELOG.md](CHANGELOG.md) — Sürüm geçmişi

## Ekip
**Beyza Betül Demir** (OCR, Embedding, Hibrit Arama, Performans, Güvenlik, Değerlendirme & Teslim) · **Melike Sude Tekin** (Tasarım Sistemi, Veritabanı, CRUD, Arayüz, Gizlilik & UX Cilası)
