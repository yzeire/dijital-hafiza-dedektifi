# Faz 13 — Güvenlik Denetimi ve Sertleştirme
**Gün:** Gün 18–19 · **Sorumlu:** Beyza & Melike · **Dal:** `faz/13-guvenlik` · **Ön koşul:** Faz 12 tamam

## Hedef
Tüm kod tabanını güvenlik açısından taramak, saldırı senaryolarını test etmek ve açıkları kapatmak.

## TODO

**Tehdit modeli**
- [x] `docs/SECURITY.md`: varlıklar (kişisel görseller, notlar), güven sınırları, tehditler (STRIDE-lite), kabul edilen riskler
- [x] Ağ envanteri: uygulamanın yaptığı tüm dış ağ çağrıları (yalnızca link özeti + ilk model indirme) tabloda

**Otomatik tarama**
- [x] `bandit -r app -ll` temiz; `pip-audit -r requirements.txt` temiz (bulgu varsa gerekçeli çözüm/yükseltme PR'ı)
- [x] Gizli bilgi taraması (gitleaks veya `git grep` kalıpları); `git ls-files` içinde `data/`, `*.db`, `.env` yok
- [x] `ruff` `S` (bandit) kuralları açık

**Saldırı testleri (`tests/security/`)**
- [x] Yükleme: sahte uzantı, 11 MB, bozuk/polyglot dosya, decompression bomb, SVG/HTML içeren 'png'
- [x] Path traversal: `../../etc/passwd`, mutlak yol, sembolik bağ; UUID adlandırma doğrulaması
- [x] SQL/FTS enjeksiyonu: `' OR 1=1 --`, `"*"`, `NEAR(`, çok uzun sorgu
- [x] XSS: başlık/not/OCR/link özetinde `<script>`, `<img onerror>` → ekranda **metin olarak** görünür, çalışmaz
- [x] SSRF: loopback, 169.254.169.254, DNS rebinding benzeri yönlendirme, `file://`, `gopher://`

**Sertleştirme**
- [x] Streamlit yapılandırması gözden geçirme (127.0.0.1, XSRF, CORS, `maxUploadSize`); `data/` klasör izinleri (yalnızca kullanıcı)
- [x] Loglarda kişisel veri yok (örnek log incelemesi); hata ekranlarında stack trace yok (üretim modu)
- [x] Bağımlılık sabitleme ve `requirements` hash'li kurulum notu (`pip-audit` entegrasyonu CI'da)

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Bu fazın tamamı güvenlik. Kritik/yüksek bulgu kalırsa faz bitmez ve MVP teslim edilmez.
- **Performans ve Hız:** Güvenlik kontrolleri hız bütçesini bozmuyor (bench yeniden koşulur, fark < %10).
- **Kullanıcı Deneyimi:** Güvenlik hataları kullanıcıya sade anlatılır; güvenlik uyarıları (ör. engellenen link) nedenini söyler: 'Bu adres cihazının iç ağına işaret ettiği için açılmadı.'
- **Front-End Tasarım Kalitesi:** Gizlilik bildirimleri tasarımla tutarlı (bileşen: `privacy_notice`); tehlikeli eylemler görsel olarak ayrışık.

## Bitti sayılır (DoD)
- [x] Bandit + pip-audit temiz
- [x] Saldırı testleri yeşil (hepsi engelleniyor)
- [x] `docs/SECURITY.md` hazır
- [x] Git geçmişinde sır/veri yok

## Git
- Dal: `faz/13-guvenlik` · Issue/Milestone: "Faz 13 — Güvenlik Denetimi ve Sertleştirme"
- Örnek commit'ler: `test(security): saldırı senaryoları`, `docs(security): tehdit modeli`, `fix(security): <bulgu>`
- Bitişte: PR `[Faz 13] Güvenlik Denetimi ve Sertleştirme` → CI yeşil → squash merge → `git tag faz-13-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
