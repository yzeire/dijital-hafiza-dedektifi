# Faz 05 — Streamlit İskeleti, Tema ve İçerik Ekleme Ekranı
**Gün:** Gün 5–8 · **Sorumlu:** Melike · **Dal:** `faz/05-arayuz-iskelet` · **Ön koşul:** Faz 04 tamam

## Hedef
Çok sayfalı uygulama kabuğu, tasarım sistemi bileşenleri ve 'İçerik Ekle' ekranının (FR-01) OCR'sız/sahte servisle çalışan hali.

## TODO

**Kabuk**
- [ ] `st.navigation` ile 3 sayfa: **Ara**, **İçerik Ekle**, **Arşiv & Gizlilik**; kenar çubuğu (logo/ad, sayfa linkleri, 'yalnızca yerel' rozeti)
- [ ] `inject_styles()` her sayfada; Streamlit menü/footer gizleme, sayfa genişliği ve iç boşluk ayarı
- [ ] Servis bağlama: `app/core/container.py` (DB, storage, sahte/gerçek OCR+embedder seçimi) `@st.cache_resource` ile

**Bileşenler (`app/ui/components/`)**
- [ ] `page_header`, `type_badge`, `tag_chip`, `empty_state`, `privacy_notice`, `ocr_confidence_badge` (placeholder), `result_card` (statik)
- [ ] Bileşen galerisi sayfası (yalnızca geliştirmede): `app/pages/_galeri.py` — tüm bileşenler ve durumlar yan yana

**İçerik Ekle ekranı (mockup: fig5)**
- [ ] 3 sekme: Ekran Görüntüsü · Kısa Not · Web Bağlantısı; ortak meta formu (başlık, tarih, etiketler, kişisel ipucu notu)
- [ ] `st.form` + `st.file_uploader(type=[png,jpg,jpeg,webp])`; yüklenen görselin önizlemesi
- [ ] Kaydet → `items_service` çağrısı → başarı bildirimi + 'Bir tane daha ekle' / 'Arşivde gör' eylemleri
- [ ] Doğrulama hataları alanın yanında Türkçe mesajla

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Yükleme yalnızca `items_service` üzerinden (UI doğrudan dosya yazmaz); başlık/not `html.escape` olmadan HTML'e basılmaz; `unsafe_allow_html` yalnızca bileşenlerde ve escape sonrası.
- **Performans ve Hız:** Servis konteyneri `cache_resource`; sayfa geçişlerinde DB bağlantısı/yeniden başlatma yok; önizleme küçük resimle.
- **Kullanıcı Deneyimi:** ≤ 3 tıkta kayıt; boş durum ('Henüz kayıt yok — ilk ekran görüntünü ekle'); kaydetme sırasında spinner; hatalar alan bazlı.
- **Front-End Tasarım Kalitesi:** Mockup fig5'e sadık düzen; token'lar; bileşen galerisinde her durum tasarlı; 1280 px + 390 px ekran görüntüsü `docs/screens/faz-05-*.png`.

## Bitti sayılır (DoD)
- [ ] 3 sayfa gezilebilir
- [ ] Not, link ve görsel kaydı DB'ye düşüyor (sahte OCR ile)
- [ ] Bileşen galerisi hazır
- [ ] Ekran görüntüleri mockup'la karşılaştırıldı
- [ ] Testler + lint yeşil

## Git
- Dal: `faz/05-arayuz-iskelet` · Issue/Milestone: "Faz 05 — Streamlit İskeleti, Tema ve İçerik Ekleme Ekranı"
- Örnek commit'ler: `feat(ui): sayfa kabuğu ve tema`, `feat(ui): bileşen kütüphanesi`, `feat(ui): içerik ekle ekranı`
- Bitişte: PR `[Faz 05] Streamlit İskeleti, Tema ve İçerik Ekleme Ekranı` → CI yeşil → squash merge → `git tag faz-05-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
