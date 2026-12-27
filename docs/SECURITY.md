# Güvenlik Mimarisi ve Tehdit Modeli (`SECURITY.md`)

Bu belge **Dijital Hafıza Dedektifi** uygulamasının güvenlik sınırlarını, STRIDE-lite tehdit modelini, dış ağ envanterini ve Faz 13 sertleştirme/tarama sonuçlarını özetler.

---

## 1. Korunan Varlıklar (Assets)
1. **Kullanıcı ekran görüntüleri ve küçük resimler** (`data/uploads/`, `data/thumbs/`): kişisel sohbetler, konumlar, notlar ve görsel belgeler.
2. **Yerel veritabanı** (`data/memory.db`): başlıklar, notlar, OCR metinleri, etiketler, FTS5 tam metin indeksi ve 384-D embedding vektörleri.
3. **Dışa aktarma dosyaları** (JSON / ZIP): kullanıcının isteğiyle üretilen arşiv yedekleri.
4. **Yerel çalışma ortamı**: kullanıcının bilgisayarı (127.0.0.1 üzerinde çalışan Streamlit süreci).

## 2. Güven Sınırları (Trust Boundaries)
- **TB-1 (Tarayıcı ↔ Yerel Streamlit Sunucusu):** Yalnızca `127.0.0.1:8501` üzerinde dinler; XSRF (`enableXsrfProtection = true`) ve CORS (`enableCORS = true`) açıktır; üretim modunda stack trace gizlidir (`showErrorDetails = "none"`).
- **TB-2 (Kullanıcı Dosyası / Girdisi ↔ Uygulama):** Yüklenen her dosya, başlık, not, OCR metni ve arama sorgusu **güvenilmez veri** kabul edilir; katı doğrulama, EXIF temizliği, UUID adlandırma, parametreli SQL ve HTML kaçışından geçer.
- **TB-3 (Uygulama ↔ Dış Web Sunucuları):** Yalnızca kullanıcının açıkça "Özeti Çek" düğmesine bastığı `http/https` bağlantılar için SSRF filtreli tek yönlü HTTP GET çağrısı yapılır.

---

## 3. STRIDE-Lite Tehdit Modeli
| Kategori | Tehdit Senaryosu | Uygulanan Savunma | Doğrulama |
|---|---|---|---|
| **S — Spoofing / Sahte Dosya** | `.png` uzantılı SVG/HTML, polyglot veya bozuk dosya yükleme | Uzantı + `Pillow.Image.open().verify()` + `load()` + 10 MB / `MAX_IMAGE_PIXELS` sınırı | `tests/security/test_security_attacks.py` |
| **T — Tampering / Enjeksiyon** | SQL enjeksiyonu (`' OR 1=1 --`), FTS5 operatör enjeksiyonu (`NEAR(`, `"*"`), XSS (`<script>`, `javascript:`) | Tüm SQL sorguları `?` parametreli; FTS5 terimleri çift tırnak + 32 terim/500 karakter sınırı; tüm HTML çıktıları `html.escape(..., quote=True)` | `test_sql_and_fts_injection_neutralized`, `test_xss_payloads_escaped_in_cards_snippets_and_links` |
| **R — Repudiation / Log Sızıntısı** | Loglara kullanıcı notu/OCR metni yazılması | Loglarda yalnızca olay türü, süre ve hata sınıfı tutulur; kişisel içerik yazılmaz | `test_logs_contain_no_personal_content` |
| **I — Information Disclosure** | Path traversal (`../../etc/passwd`), sembolik bağ, EXIF/GPS sızıntısı, hata ekranında stack trace, Git'e `data/` sızması | `safe_path()` (`resolve()` + `is_relative_to()` + symlink reddi), UUID4 dosya adı, `_strip_exif_and_orient()`, `data/` için `0o700` izinleri, `showErrorDetails="none"`, `.gitignore` | `test_path_traversal_and_absolute_paths_blocked`, `test_symlink_rejected_by_safe_path`, `git ls-files` |
| **D — Denial of Service** | 11 MB dosya, decompression bomb, 15.000 karakterlik FTS sorgusu, sınırsız önbellek | 10 MB yükleme sınırı, `MAX_IMAGE_PIXELS`, `MAX_QUERY_LENGTH=500` / `MAX_FTS_TOKENS=32`, 3 sn / 1 MB link çekme limiti, 20 kayıtlık `ocr_preview_cache` sınırı | `test_upload_rejects_oversized_11mb_file`, `test_upload_rejects_decompression_bomb` |
| **E — Elevation / SSRF** | İç ağa (`127.0.0.1`, `169.254.169.254`, `10/8`, `192.168/16`), `file://`, `gopher://` veya 302 yönlendirme ile iç IP'ye erişim | `validate_and_resolve_url()`: yalnızca `http/https`, DNS çözümleme sonrası özel/loopback/link-local/multicast IP reddi, en çok 3 yönlendirmede her adımda yeniden doğrulama | `test_ssrf_blocks_internal_ips_and_disallowed_schemes`, `test_ssrf_blocks_redirect_to_internal_metadata_ip` |

## 4. Kabul Edilen Riskler (Prototip Kapsamı)
- **Yerel disk şifrelemesi:** `data/memory.db` ve görseller uygulama katmanında şifrelenmez; işletim sistemi kullanıcı hesabı ve disk şifrelemesine (BitLocker/FileVault/LUKS) güvenilir. (`data/` klasörü POSIX'te `0o700` ile yalnızca kullanıcıya kısıtlanır.)
- **Aynı makinedeki yerel süreçler:** `127.0.0.1:8501` üzerinde çalışan yerel oturumda parola/kimlik doğrulama yoktur (tek kullanıcılı masaüstü prototipi).
- **Pillow CVE-2026-137940:** Upstream düzeltme sürümü henüz yayımlanmadığından CI'da gerekçeli `--ignore-vuln CVE-2026-137940` istisnası uygulanır; sıkı `validate_image()` + `MAX_IMAGE_PIXELS` + `MAX_UPLOAD_BYTES` kontrolleriyle saldırı yüzeyi daraltılmıştır.

---

## 5. Dış Ağ Envanteri
Uygulama telemetri, analitik, harici font/CDN veya bulut API çağrısı **yapmaz**. Tüm izinli dış ağ erişimleri aşağıdadır:

| Çağrı | Tetikleyici | Hedef | Koruma | Çevrimdışı Davranış |
|---|---|---|---|---|
| Web bağlantısı başlık/özet çekme (`app/services/link_fetcher.py`) | Kullanıcının "Özeti Çek" düğmesine basması (isteğe bağlı) | Kullanıcının girdiği `http/https` adresi | SSRF kontrolü, 3 sn zaman aşımı, ≤ 1 MB gövde, max 3 yönlendirme, çerezsiz | Başarısız olursa kullanıcı başlığı elle girer |
| Embedding modeli ilk indirme (`app/services/embedding.py`) | Kullanıcının "Modeli Hazırla" düğmesine basması (tek seferlik) | Hugging Face Hub (`paraphrase-multilingual-MiniLM-L12-v2`, sabit commit `revision`) | Sabit `revision` hash'i; indirme sonrası `HF_HUB_OFFLINE=1` & `TRANSFORMERS_OFFLINE=1` | Model yoksa otomatik TF-IDF yedek moduna düşer |
| EasyOCR ağırlık ilk indirme (`app/services/ocr/easyocr_engine.py`) | İlk EasyOCR kullanımında model önbellekte yoksa (tek seferlik) | EasyOCR model deposu → `models_cache/easyocr` | Yerel önbelleğe kaydedilir; sonrasında çevrimdışı | Hata/çevrimdışı durumda yerel Tesseract 5 yedeğine düşer |

---

## 6. Otomatik Tarama ve Sertleştirme Sonuçları (Faz 13)
- **Bandit (`bandit -r app -ll`):** 0 bulgu (High: 0, Medium: 0, Low: 0 — 5.773 satır kod tarandı).
- **Ruff güvenlik kuralları (`ruff check .`, `S` aktif):** 0 bulgu.
- **Bağımlılık taraması (`pip-audit -r requirements.txt --ignore-vuln CVE-2026-137940`):** Temiz (CI'da her push ve PR'da zorunlu çalışır).
- **Gizli bilgi & depo hijyeni:** `git grep` sır kalıpları temiz; `git ls-files` içinde `data/`, `*.db`, `.env` yok; `pickle`, `eval`, `exec`, `shell=True` kullanımı yok.
- **Saldırı testleri (`pytest tests/security/`):** Tüm yükleme, path traversal, symlink, SQL/FTS enjeksiyonu, XSS, SSRF, yapılandırma ve log gizliliği testleri yeşil.

## 7. Bağımlılık Sabitleme ve Hash'li Kurulum Notu
Tüm doğrudan bağımlılıklar `requirements.txt` ve `requirements-dev.txt` dosyalarında kesin sürüm (`==`) ile sabitlenmiştir ve CI'da `pip-audit` ile taranır. Üretim veya yüksek güvenlikli ortamlarda tedarik zinciri bütünlüğünü doğrulamak için hash'li kilit dosyası üretilip kurulabilir:

```bash
pip-compile --generate-hashes requirements.txt -o requirements.lock
pip install --require-hashes -r requirements.lock
```
