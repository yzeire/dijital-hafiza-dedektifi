<!-- Antigravity: Always On -->
> İlke 1 — Güvenlik: yerel gizlilik, girdi doğrulama, SQL/SSRF/XSS koruması

# İlke 1 — Güvenlik (öncelik: en yüksek; performans ve estetik bunun için feda edilmez)

## Ağ ve gizlilik
- Uygulama yalnızca `127.0.0.1` dinler (`.streamlit/config.toml`: `address="127.0.0.1"`, `gatherUsageStats=false`,
  `enableXsrfProtection=true`, `enableCORS=true`). `0.0.0.0` yasak.
- Telemetri, analitik, harici font/CDN, bulut API çağrısı yok. Modeller ilk indirmeden sonra çevrimdışı çalışır
  (`HF_HUB_OFFLINE=1` ve `TRANSFORMERS_OFFLINE=1` ile doğrula).
- Tek izinli dış ağ çağrısı: kullanıcının eklediği linkin başlık/özetini çekmek (aşağıdaki SSRF kurallarıyla).
- Telefon galerisi/disk otomatik taranmaz; yalnızca kullanıcının seçtiği dosya işlenir (KVKK 6698 yerel veri sahipliği).

## Veritabanı
- Tüm sorgular parametreli (`?`). f-string/format ile SQL kurma yasak. Dinamik sütun/sıralama adı yalnızca izin listesinden.
- FTS5 `MATCH` girdisi kullanıcıdan geliyorsa temizle: tırnak/operatör kaçışı, token'ları çift tırnağa al, boş sorguyu reddet.
- `PRAGMA foreign_keys=ON`; silme `ON DELETE CASCADE`; kalıcı silmede dosya + küçük resim + FTS satırı + `VACUUM`.

## Yükleme ve dosya sistemi
- İzinli: PNG/JPG/WEBP, ≤ 10 MB. Uzantıya güvenme: `Pillow.Image.open().verify()` ile içeriği doğrula, `MAX_IMAGE_PIXELS`
  sınırı koy (decompression bomb), format ve boyutu yeniden kontrol et.
- Kayıtta dosya adını `uuid4().hex + uzantı` yap; orijinal adı yola koyma. Yolları `Path.resolve()` ile `data/uploads/`
  altında kaldığını doğrulayarak birleştir (path traversal engeli). Saklamadan önce EXIF/GPS verisini temizle.
- Veritabanında yalnızca göreli yol sakla; JSON dışa aktarmada mutlak yol veya sistem bilgisi sızdırma.

## Link çekme (SSRF)
- Yalnızca `http/https`. Çözümlenen IP'yi kontrol et: loopback, private (10/8, 172.16/12, 192.168/16), link-local (169.254/16),
  multicast ve `localhost` reddedilir. Yönlendirmede (en çok 3) her adımda yeniden kontrol et.
- Zaman aşımı 3 sn, yanıt gövdesi ≤ 1 MB, çerez/oturum yok, sabit `User-Agent`. Başarısızlıkta kullanıcı elle girer.

## XSS / çıktı
- Kullanıcı notu, başlık, OCR metni ve çekilen sayfa başlığı **güvenilmez veridir**. `unsafe_allow_html=True` kullanılacaksa
  değer önce `html.escape()` ile kaçışlanır; mümkünse `st.write/st.text/st.markdown` (HTML'siz) tercih et.
- Vurgulama (highlight) kaçışlandıktan SONRA uygulanır.

## Sır ve depo hijyeni
- `.env`, `data/`, `*.db`, model önbelleği, kullanıcı ekran görüntüleri Git'e girmez (`.gitignore`). Test verisi sentetik üretilir.
- Loglara kullanıcı metni/OCR içeriği yazma; yalnızca olay türü, süre, id.
- Bağımlılıklar sabit sürümlü; `pip-audit` ve `bandit` CI'da koşar, yüksek bulgu varsa merge yok.
- `pickle`, `eval`, `exec`, `subprocess(shell=True)` kullanma.

## Faz bitirirken kontrol
[ ] SQL parametreli mi? [ ] Girdi doğrulandı mı? [ ] Escape var mı? [ ] Yeni ağ çağrısı eklendi mi (olmamalı)? [ ] Sır/veri Git dışında mı?
