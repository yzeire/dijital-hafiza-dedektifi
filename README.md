# Dijital Hafıza Dedektifi

> Ekran görüntülerini, kısa notları ve web bağlantılarını dosya adını hatırlamadan, **günlük konuşma diliyle** bulan **%100 yerel ve çevrimdışı** kişisel hafıza asistanı.

[![Python 3.12](https://img.shields.io/badge/Python-3.12-2D2A5E)](docs/TECH-STACK.md)
[![Streamlit 1.68](https://img.shields.io/badge/Streamlit-1.68-D96B27)](docs/TECH-STACK.md)
[![Yerel & Gizli](https://img.shields.io/badge/Gizlilik-%25100%20Yerel-1D7A5F)](docs/SECURITY.md)

---

## Ne Yapar?
- **Web + Android Birleşik Deneyim (v2.0):** Aynı hesapla hem masaüstü/mobil web üzerinden hem de **Android APK** uygulamasından giriş yapın; tüm kayıtlar, çizimler, tema ve arka plan tercihleri iki platformda otomatik senkronize çalışır.
- **Kişisel Hesap ve Veri İzolasyonu:** `scrypt` tuzlu parola hashleme, SHA-256 oturum belirteçleri (`Bearer`), kullanıcıya özel SQLite veri alanı ve dosya klasörü (`data/uploads/u_<id>/`). Kullanıcılar birbirlerinin kayıtlarına, çizimlerine veya görsellerine kesinlikle erişemez.
- **Çoklu Tema & Özel Arka Plan:** Koyu tema, Açık tema ve Sistem temasını takip etme; hazır arka plan galerisi, düz renk, gradient, cihazdan fotoğraf seçme ve varsayılana döndürme (hesapta kalıcı saklanır).
- **Çizim Defterim:** Beyaz boş sayfada fare veya parmakla özgürce çizim (renk paleti, kalem kalınlığı, silgi, Geri Al / İleri Al, temizle, yeni sayfa, PNG dışa aktarma) ve tek tıkla kişisel dijital hafızaya kaydetme.
- **3+1 Tür İçerik Tek Hafızada:** Ekran görüntüsü (PNG/JPG/WEBP), kısa not, web bağlantısı ve çizim; etiket ve tarihle düzenleme.
- **Canlı OCR Önizleme:** Yüklenen ekran görüntülerindeki Türkçe/İngilizce yazıları EasyOCR (ve yedek Tesseract 5) ile otomatik çıkarır; kaydetmeden önce düzenleyebilirsiniz.
- **Günlük Dille Hibrit Arama:** *"Geçen ay arkadaşımın önerdiği uygun fiyatlı kafe"* gibi doğal Türkçe cümleleri 384-D çok dilli anlamsal vektör (`paraphrase-multilingual-MiniLM-L12-v2`) + SQLite FTS5 BM25 ile arar. Model yoksa kesintisiz **TF-IDF yedeğine** düşer.
- **%100 Yerel Gizlilik (KVKK 6698):** Otomatik galeri/disk taraması veya telemetri yoktur. Tüm verinizi tek tıkla **JSON/ZIP** olarak dışa aktarabilir, hesabınızı veya tüm kayıtlarınızı `VACUUM` ile kalıcı olarak silebilirsiniz.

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

- **Streamlit Web Arayüzü:** `http://127.0.0.1:8501`
- **Birleşik FastAPI Backend + Modern Mobil/Web Arayüzü:**
  ```bash
  uvicorn backend.api:app --host 0.0.0.0 --port 8000
  ```
  *(Üretim dağıtımında HTTPS için Nginx/Caddy ters vekil arkasında çalıştırın.)*

---

## Android Mobil Uygulaması ve APK Kurulumu

- **Doğrudan APK İndirme (Test / Debug Sürümü):** [GitHub Releases (`v2.0.0-android-debug`)](https://github.com/yzeire/dijital-hafiza-dedektifi/releases/tag/v2.0.0-android-debug) sayfasından `dijital-hafiza-dedektifi-debug.apk` dosyasını indirin.
- **Not (Test vs Dağıtım APK):** Yayınlanan `dijital-hafiza-dedektifi-debug.apk` dosyası test/geliştirme amaçlı imzalanmış **debug APK**'dır. Google Play / üretim dağıtımı için kendi `release.keystore` anahtarınızla `./gradlew assembleRelease` çalıştırılmalıdır.
- **Android Telefona Kurulum:**
  1. APK dosyasını telefonunuza indirin ve *Bilinmeyen uygulamalara izin ver* seçeneğini onaylayarak kurun.
  2. Uygulamayı açtığınızda **Giriş** ekranındaki *Sunucu Bağlantı Ayarı (HTTPS)* alanına FastAPI backend adresinizi yazın (ör. `https://sunucunuz.com` veya aynı Wi-Fi'da `http://<bilgisayar-ip>:8000`, Android emülatörde `http://10.0.2.2:8000`).
  3. Aynı e-posta ve şifre ile hem web hem Android uygulamasında oturum açabilirsiniz.
- **Kaynak Koddan APK Derleme:**
  ```bash
  cd mobile
  npm install
  npm run build
  npx cap sync android
  cd android && ./gradlew assembleDebug
  ```
  *(Ayrıca `.github/workflows/build-android-apk.yml` ile GitHub Actions üzerinde her değişiklikte otomatik APK derlenir.)*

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
