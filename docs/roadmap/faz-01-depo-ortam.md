# Faz 01 — Depo, GitHub ve Geliştirme Ortamı
**Gün:** Gün 1 · **Sorumlu:** Beyza & Melike · **Dal:** `faz/01-depo-ortam` · **Ön koşul:** Yok

## Hedef
Boş bir projeden, GitHub'a yüklenmiş, CI'lı, kuralları yerleşik ve çalışan bir Streamlit iskeletine ulaşmak.

## TODO

**Ortam**
- [x] Python 3.12 sanal ortam: `python3.12 -m venv .venv` ve etkinleştir
- [x] CPU torch kur, ardından `pip install -r requirements-dev.txt` (bkz. docs/TECH-STACK.md)
- [x] Tesseract 5 + `tur`/`eng` dil paketlerinin kurulu olduğunu doğrula (`tesseract --list-langs`)
- [x] `scripts/check_env.py` yaz: Python sürümü, SQLite FTS5 desteği (`PRAGMA compile_options`), Tesseract, model önbelleği durumu

**Proje iskeleti**
- [x] Klasörler: `app/{ui,ui/components,services,db,core}`, `app/pages`, `data/uploads`, `data/thumbs`, `tests/{unit,integration,fixtures}`, `scripts`, `docs/{assets,screens}`
- [x] `app/main.py` (boş sayfa + başlık), `app/core/config.py` (yollar, eşikler, model adı sabitleri)
- [x] `pyproject.toml`: ruff (line-length 100, select E,F,I,B,S,UP) ve pytest (`markers: slow`) ayarları
- [x] `docs/BACKLOG.md` ve `docs/RAPOR-OZET.md` (rapordan kapsam, FR-01–FR-08, Tablo 10.1 hedefleri; 1 sayfa)

**GitHub**
- [x] `git init -b main`; ilk commit: iskelet + kural dosyaları + roadmap
- [x] `gh auth status` kontrol et (girişli değilse DUR, kullanıcıdan `gh auth login` iste)
- [x] Mevcut GitHub deposuna (`yzeire/dijital-hafiza-dedektifi`) `origin` bağlandı ve push edildi
- [x] Milestone'lar: `v0.1.0-mvp`, `v1.0.0`; her faz için bir Issue aç (şablon: `.github/ISSUE_TEMPLATE/faz-gorevi.md`)
- [x] Etiketler: `faz`, `bug`, `ux`, `guvenlik`, `performans`; `main` için PR zorunlu + CI yeşil kuralı (mümkünse Branch protection)
- [x] Ekip arkadaşını (Beyza/Melike) depoya collaborator olarak eklemek için kullanıcıya hatırlat

**CI**
- [x] `.github/workflows/ci.yml` çalışıyor; ilk PR ile CI'ın yeşil olduğunu gör

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** `.gitignore` ile `data/`, `*.db`, `.env`, model önbelleği Git dışında; `streamlit run` yalnızca 127.0.0.1; `gatherUsageStats=false`.
- **Performans ve Hız:** Soğuk açılış ölçümü için `scripts/bench.py` taslağı (henüz boş) ve `docs/PERF.md` başlığı oluşturulur.
- **Kullanıcı Deneyimi:** README'de 5 komutla kurulum ve çalıştırma; hata mesajları `check_env.py` içinde anlaşılır Türkçe.
- **Front-End Tasarım Kalitesi:** `.streamlit/config.toml` teması (indigo/kehribar/adaçayı) uygulanmış; boş sayfa bile token renkleriyle açılıyor.

## Bitti sayılır (DoD)
- [x] Depo GitHub'da, `main` + ilk faz dalı görünür
- [x] CI yeşil
- [x] `streamlit run app/main.py` 127.0.0.1:8501'de açılır
- [x] `python scripts/check_env.py` tüm maddeleri ✅ gösterir

## Git
- Dal: `faz/01-depo-ortam` · Issue/Milestone: "Faz 01 — Depo, GitHub ve Geliştirme Ortamı"
- Örnek commit'ler: `chore: proje iskeleti`, `chore(ci): github actions`, `docs: roadmap ve kural dosyaları`
- Bitişte: PR `[Faz 01] Depo, GitHub ve Geliştirme Ortamı` → CI yeşil → squash merge → `git tag faz-01-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
