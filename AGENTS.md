# AGENTS.md — Dijital Hafıza Dedektifi (her oturumda ilk okunacak dosya)

Yerel, %100 çevrimdışı çalışan Python + Streamlit uygulaması: kullanıcının seçtiği ekran görüntüsü / not / web
bağlantısını OCR + çok dilli embedding + SQLite FTS5 ile **günlük konuşma diliyle** aratır. 3 haftalık (21 gün)
prototip, 2 kişilik ekip (Beyza Betül Demir: OCR/arama · Melike Sude Tekin: arayüz/veritabanı).
Kaynak rapor özeti: `docs/RAPOR-OZET.md` · Rapor görselleri: `docs/assets/`

## 1. Çalışma düzeni (TOKEN DOSTU — bağlam şişmesini önle)
1. Önce `docs/roadmap/ROADMAP.md` içindeki **durum tablosunu** oku, aktif fazı bul.
2. **Yalnızca aktif faz dosyasını** (`docs/roadmap/faz-XX-*.md`) oku. Diğer faz dosyalarını AÇMA.
3. Gerekirse tek bir ilke kuralını aç (`.cursor/rules/0X-*.mdc` veya `.agent/rules/0X-*.md`); hepsini birden yükleme.
4. Faz bitince: TODO kutularını `[x]` yap → ROADMAP durum tablosunu güncelle → test + lint yeşil → commit → push → PR.
5. Faz sonunda DUR, kısa rapor ver (yapılan, test sonucu, sapma, sonraki faz). Kullanıcı onayı olmadan sonraki faza geçme.
6. Büyük dosyaları baştan sona okuma; ilgili fonksiyonu ara (grep) ve yalnızca onu oku. Faz dışı refactor yapma.

## 2. Teknoloji (kesin sürümler: `docs/TECH-STACK.md`)
Python 3.12 · Streamlit 1.68.0 · SQLite3 (WAL + FTS5) · EasyOCR 1.7.2 + Tesseract 5 (pytesseract 0.3.13) ·
sentence-transformers 6.3.0 (`paraphrase-multilingual-MiniLM-L12-v2`, 384-D) · NumPy 2.5.5 · scikit-learn 1.10.0 ·
Pillow 13.0.0 · requests 2.34.2 · beautifulsoup4 4.15.0 · pytest 9.2.0 · ruff 0.17.7. Yeni bağımlılık ekleme; gerekirse önce sor.

## 3. Dört ana ilke (her görevde uygulanır — ayrıntı: kural dosyaları)
**(i) Güvenlik** (`01-guvenlik`): yalnız 127.0.0.1 · her SQL parametreli · yüklemeyi doğrula (uzantı+içerik+≤10 MB+piksel
limiti) · dosya adını UUID yap, kullanıcı girdisini yola koyma · link çekmede SSRF koruması · kullanıcı/OCR metnini HTML'e
asla ham basma (escape) · telemetri/bulut çağrısı yok · gizli bilgi ve `data/` asla Git'e girmez.
**(ii) Performans ve Hız** (`02-performans`): 500 kayıtta hibrit arama < 500 ms, TF-IDF < 250 ms, OCR < 4 sn/görsel ·
modeller `@st.cache_resource` ile tek sefer · vektörler normalize → matris çarpımı · ağır işi `rerun` içinde tekrarlama ·
ölçmeden optimize etme (`scripts/bench.py`).
**(iii) Kullanıcı Deneyimi** (`03-ux`): her işlemde yükleniyor/başarı/hata durumu · boş durum ekranları · sade Türkçe
mikro-metin · yıkıcı eylemde onay · OCR metni kaydetmeden önce düzenlenebilir · ≤ 3 tıkta kayıt ekleme · klavye ve erişilebilirlik.
**(iv) Front-End Tasarım Kalitesi** (`04-frontend-tasarim`): tasarım token'ları (indigo #2D2A5E, kehribar #D96B27, adaçayı
#1D7A5F) · tek tipografi ölçeği · 4/8 px boşluk ızgarası · "varsayılan Streamlit" görünümünde bırakma · rozet/kart bileşenleri ·
WCAG AA kontrast · 1280 px ve 390 px'te ekran görüntüsüyle doğrula.

## 4. Kapsam dışı (ASLA ekleme)
Galeri/disk otomatik tarama · bulut hesabı/senkron · PDF/Word/ses/video işleme · el yazısı/nesne/yüz tanıma (CLIP) · mobil
uygulama · harici vektör DB · React/FastAPI. İstek gelirse "kapsam dışı" de ve `docs/BACKLOG.md`'ye not düş.

## 5. Git (ayrıntı: `05-git-akisi`)
Her faz = bir dal `faz/XX-kisa-ad` → küçük, anlamlı commit'ler (Conventional Commits, Türkçe açıklama) → PR → CI yeşil → `main`'e
squash merge → faz etiketi. Günde en az bir kez `git push`. Doğrudan `main`'e commit yok. Tüm geliştirme GitHub üzerinden izlenir.

## 6. Kod kalitesi
Tip ipuçları, kısa fonksiyonlar, katmanlar: `app/ui` (Streamlit) → `app/services` → `app/db` / `app/core`. UI içinde SQL veya model
çağrısı yok. Her yeni servis için en az bir pytest. `ruff check` + `ruff format --check` + `pytest` geçmeden commit atma.
