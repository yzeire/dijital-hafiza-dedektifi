# Teknoloji Yığını ve Kesin Sürümler
Doğrulama tarihi: 17 Aralık 2026 (PyPI güncel sürümleri; bağımlılık çözümlemesi `pip install --dry-run` ile sınandı).
Kural: sürümler `==` ile sabitlenir; yükseltme ancak ayrı PR + test ile yapılır. Rapor Tablo 7.1 ile uyumludur.

## Çalışma zamanı
| Bileşen | Sürüm | Not |
|---|---|---|
| Python | **3.12.x** (rapor: 3.11+) | `.python-version` = 3.12; tüm bağımlılıklar çözümlemede uyumlu |
| SQLite | ≥ 3.45 (Python ile gelen) | FTS5 + WAL gerekli; `scripts/check_env.py` `PRAGMA compile_options` ile FTS5'i doğrular |
| Tesseract OCR | **5.x** + `tur` ve `eng` dil paketleri | Sistem paketi (apt/brew/Windows installer); yalnızca yedek motor |
| Git / GitHub CLI | Git ≥ 2.40, `gh` ≥ 2.60 | Depo oluşturma ve PR akışı |

## Uygulama bağımlılıkları (`requirements.txt`)
| Paket | Sürüm | Görev |
|---|---|---|
| streamlit | **1.68.0** | Web arayüzü |
| easyocr | **1.7.2** | Birincil OCR (tr, en) |
| pytesseract | **0.3.13** | Tesseract yedek motor sarmalayıcı |
| sentence-transformers | **6.3.0** | Yerel embedding (MiniLM-L12-v2) |
| torch | **2.15.0** (**CPU** tekerleği) | easyocr + sentence-transformers altyapısı |
| numpy | **2.5.5** | Vektör matrisi, nokta çarpımı |
| scikit-learn | **1.10.0** | TF-IDF yedek arama |
| pillow | **13.0.0** | Görsel doğrulama, ön işleme, küçük resim |
| requests | **2.34.2** | Link başlık/özet çekme |
| beautifulsoup4 | **4.15.0** | HTML ayrıştırma |

Kurulum notu: CUDA paketleri GB'larca yer kaplar; CPU torch ile kur:
`pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu` sonra `pip install -r requirements.txt`.

## Geliştirme (`requirements-dev.txt`)
| Paket | Sürüm | Görev |
|---|---|---|
| pytest | **9.2.0** | Birim/entegrasyon testi |
| pytest-cov | **7.1.0** | Kapsam (hedef ≥ %70 services/db) |
| ruff | **0.17.7** | Lint + format |
| bandit | **1.9.4** | Güvenlik statik analizi |
| pip-audit | **2.10.1** | Bağımlılık zafiyet taraması |
| playwright (isteğe bağlı) | son kararlı | UI ekran görüntüsü doğrulaması (yalnızca dev) |

## Model
- `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384-D, 50+ dil).
  - Sabitlenen revizyon (`revision=`): `e8f8c211226b894fcb81acc59f3b34ba3efd5f42` (Faz 08 — `app/core/config.py`: `EMBEDDING_MODEL_REVISION`).
  - `trust_remote_code=False`, CPU yürütme; ilk indirme sonrası `HF_HUB_OFFLINE=1` ile tamamen çevrimdışı çalışır.
- Hibrit skor: `0.75 × kosinüs + 0.25 × normalize(BM25/FTS5)`; eşik `app/core/config.py`'de ayarlanabilir.

## Bilinçli olarak seçilmeyenler
React/FastAPI, harici vektör veritabanı, bulut OCR/embedding API'leri, ORM (SQLite için `sqlite3` + repository yeterli).
