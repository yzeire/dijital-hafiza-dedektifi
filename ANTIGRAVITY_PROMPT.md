# Antigravity Prompt Paketi — Dijital Hafıza Dedektifi

Nasıl kullanılır:
1. Bu klasörün **tüm içeriğini** (AGENTS.md, GEMINI.md, .cursor, .agent, .github, docs, requirements*, vb.) boş bir proje klasörüne kopyala ve Antigravity'de o klasörü çalışma alanı olarak aç.
2. **Bölüm A**'yı yeni bir konuşmaya yapıştır (tek seferlik başlatma).
3. Ajan Faz 1'i bitirip durunca, **her yeni faz için yeni bir konuşma/oturum** aç ve **Bölüm B**'yi yapıştır (bağlamı temiz ve token dostu tutar).
4. Faz bittiğinde **Bölüm C** ile bağımsız doğrulama yaptır.
5. GitHub için bir kez `gh auth login` yap (Antigravity terminalinde). Ajan kimlik bilgisi sormayacak/uydurmayacak.

---

## BÖLÜM A — Başlatma Prompt'u (bir kez)

```
Rol: Kıdemli Python/Streamlit mühendisi, güvenlik odaklı, tasarım kalitesine önem veren bir geliştiricisin.

PROJE: "Dijital Hafıza Dedektifi" — kullanıcının kendi seçtiği ekran görüntüsü, kısa not ve web bağlantılarını OCR (EasyOCR/Tesseract)
+ çok dilli embedding (paraphrase-multilingual-MiniLM-L12-v2) + SQLite FTS5 hibrit aramasıyla, günlük konuşma diliyle
("Geçen ay arkadaşımın önerdiği uygun fiyatlı kafe") bulan, %100 yerel çalışan bir Python + Streamlit prototipi.
3 haftalık (21 gün) ödev projesi; 2 kişilik ekip. Tüm kararlar çalışma alanındaki dosyalarda yazılı.

ÖNCE ŞUNLARI YAP (başka dosya açma):
1. `AGENTS.md` dosyasını oku — bu projenin değişmez kuralları. Aynen uygula.
2. `docs/roadmap/ROADMAP.md` içindeki durum tablosunu oku.
3. `docs/TECH-STACK.md` içindeki kesin sürümleri oku. Sürümleri değiştirme, yeni bağımlılık ekleme.
4. Şimdi YALNIZCA `docs/roadmap/faz-01-depo-ortam.md` dosyasını oku ve uygula. Diğer faz dosyalarını AÇMA.

ÇALIŞMA KURALLARI:
- Token dostu çalış: yalnızca aktif faz dosyasını ve gerekli kaynak dosyaları oku; büyük dosyaları baştan sona okuma, ara (grep).
- Önce kısa bir plan çıkar (Planning mod), sonra uygula. Plan fazın TODO listesiyle birebir örtüşsün.
- DÖRT İLKE her satırda geçerli: (i) Güvenlik, (ii) Performans ve Hız, (iii) Kullanıcı Deneyimi, (iv) Front-End Tasarım Kalitesi.
  Ayrıntıları `.agent/rules/01-guvenlik.md`, `02-performans.md`, `03-ux.md`, `04-frontend-tasarim.md` içinde; ilgili görevi yaparken
  yalnızca ilgili kuralı aç. Her faz dosyasında "Dört İlke — bu faza özgü kontrol" bölümü var; onu da uygula.
- UI içeren her fazda uygulamayı çalıştır, tarayıcı aracınla 1280×800 ve 390×844 ekran görüntüsü al (`docs/screens/`), rapordaki mockup'larla
  (`docs/assets/fig4..fig6`) karşılaştır ve farkları düzelt. Sadece "çalışıyor" demek yeterli değil, görsel kaliteyi doğrula.
- Kapsam dışı hiçbir şey ekleme (AGENTS.md §4). Fikir gelirse `docs/BACKLOG.md`'ye yaz.
- Test, lint ve güvenlik kontrolleri yeşil olmadan faz bitmiş sayılmaz: `ruff check . && ruff format --check . && pytest -q`.
- Uydurma yapma: bir sürüm/komut/özellik konusunda emin değilsen çalıştırıp doğrula; sonucu belgeye yaz.

GITHUB (zorunlu, düzenli):
- Faz 1'de depoyu oluşturup GitHub'a yükle (`gh repo create dijital-hafiza-dedektifi --private --source=. --remote=origin --push`).
  `gh auth status` başarısızsa DUR ve bana `gh auth login` yapmamı söyle; kimlik bilgisi isteme/uydurma.
- Her faz için ayrı dal (`faz/XX-kisa-ad`), küçük ve sık Conventional Commit'ler (Türkçe açıklama), günde en az bir push,
  faz sonunda PR (`.github/PULL_REQUEST_TEMPLATE.md` doldurulur) → CI yeşil → squash merge → `faz-XX-tamam` etiketi.
- Kişisel veri, `data/`, `*.db`, `.env` asla commit edilmez. Test verisi sentetiktir.

FAZ SONU PROTOKOLÜ:
1. Faz dosyasındaki TODO'ları `[x]` yap, DoD'yi doğrula.
2. `docs/roadmap/ROADMAP.md` durum tablosunu ve "Aktif faz" satırını güncelle.
3. Commit → push → PR aç/merge → etiket.
4. DUR. Bana şu formatta kısa rapor ver: ✅ Yapılanlar (3–6 madde) · 🧪 Test/ölçüm sonuçları (sayılarla) · ⚠️ Sapma/sorun · 🖼 Ekran görüntüsü yolları (UI fazı ise) · ➡️ Sonraki faz.
   Onayım olmadan sonraki faza geçme.

ŞİMDİ BAŞLA: Faz 01 — Depo, GitHub ve Geliştirme Ortamı.
```

---

## BÖLÜM B — Her Faz İçin Kısa Prompt (yeni konuşmada; `NN` ve `ad` değiştir)

```
Dijital Hafıza Dedektifi projesine devam ediyoruz. Sırayla oku: (1) AGENTS.md, (2) docs/roadmap/ROADMAP.md durum tablosu,
(3) YALNIZCA docs/roadmap/faz-NN-ad.md. Başka faz dosyalarını açma.

Görev: Faz NN'i uygula. Önce faz dosyasındaki TODO'lara karşılık gelen kısa bir plan yaz, sonra uygula.
Dört ilkeyi (Güvenlik, Performans ve Hız, UX, Front-End Tasarım Kalitesi) bu faza özgü kontrol bölümüne göre uygula;
ilgili kural dosyasını `.agent/rules/` içinden yalnızca gerektiğinde aç.
Dal: faz/NN-ad. Küçük Conventional Commit'ler, düzenli push. UI varsa 1280 ve 390 px ekran görüntüsüyle doğrula.
Bitince: TODO ve ROADMAP durumunu güncelle, ruff + pytest yeşil, PR → merge → etiket, sonra DUR ve AGENTS.md'deki formatta rapor ver.
```

Faz → dosya eşlemesi:
- Faz 01: `docs/roadmap/faz-01-depo-ortam.md`  → dal `faz/01-depo-ortam`
- Faz 02: `docs/roadmap/faz-02-tasarim-sozlesme.md`  → dal `faz/02-tasarim-sozlesme`
- Faz 03: `docs/roadmap/faz-03-veritabani.md`  → dal `faz/03-veritabani`
- Faz 04: `docs/roadmap/faz-04-crud-dosya.md`  → dal `faz/04-crud-dosya`
- Faz 05: `docs/roadmap/faz-05-arayuz-iskelet.md`  → dal `faz/05-arayuz-iskelet`
- Faz 06: `docs/roadmap/faz-06-ocr-hatti.md`  → dal `faz/06-ocr-hatti`
- Faz 07: `docs/roadmap/faz-07-ocr-onizleme-link.md`  → dal `faz/07-ocr-onizleme-link`
- Faz 08: `docs/roadmap/faz-08-embedding.md`  → dal `faz/08-embedding`
- Faz 09: `docs/roadmap/faz-09-hibrit-arama.md`  → dal `faz/09-hibrit-arama`
- Faz 10: `docs/roadmap/faz-10-arama-arayuzu.md`  → dal `faz/10-arama-arayuzu`
- Faz 11: `docs/roadmap/faz-11-gizlilik-duzenleme.md`  → dal `faz/11-gizlilik-duzenleme`
- Faz 12: `docs/roadmap/faz-12-performans.md`  → dal `faz/12-performans`
- Faz 13: `docs/roadmap/faz-13-guvenlik.md`  → dal `faz/13-guvenlik`
- Faz 14: `docs/roadmap/faz-14-ux-frontend-cila.md`  → dal `faz/14-ux-frontend-cila`
- Faz 15: `docs/roadmap/faz-15-degerlendirme-teslim.md`  → dal `faz/15-degerlendirme-teslim`

---

## BÖLÜM C — Faz Sonu Bağımsız Doğrulama Prompt'u (isteğe bağlı, yeni konuşmada)

```
Denetçi rolündesin; kod yazma, yalnızca incele. AGENTS.md'yi ve docs/roadmap/faz-NN-ad.md dosyasını oku, sonra bu fazın değişikliklerini
(`git diff main...faz/NN-ad` veya birleşmiş PR) incele ve şunları raporla:
1. DoD maddelerinin her biri: ✅/❌ + kanıt (dosya:satır veya komut çıktısı).
2. Dört ilke: güvenlik (parametreli SQL, doğrulama, escape, sır), performans (ölçüm var mı, bütçe tuttu mu), UX (4 durum, Türkçe metin,
   onay), front-end (token dışı stil, bileşen tekrarı, ekran görüntüsü kanıtı).
3. Kapsam dışı eklenen bir şey var mı?
4. `ruff check . && ruff format --check . && pytest -q` çalıştır ve sonucu yaz.
Düzeltme önerilerini önem sırasıyla listele. Dosya değiştirme.
```
