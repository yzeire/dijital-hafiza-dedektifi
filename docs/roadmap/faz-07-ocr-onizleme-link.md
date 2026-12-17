# Faz 07 — Canlı OCR Önizleme ve Bağlantı Özeti
**Gün:** Gün 8–9 · **Sorumlu:** Beyza & Melike · **Dal:** `faz/07-ocr-onizleme-link` · **Ön koşul:** Faz 06 tamam

## Hedef
OCR'ı 'İçerik Ekle' ekranına bağlayıp düzenlenebilir önizleme sunmak (FR-02) ve web bağlantısı başlık/özet çekmek.

## TODO

**OCR entegrasyonu**
- [ ] Görsel yüklenince `OcrService` çağrısı (`st.status` ile aşamalar: 'Görsel hazırlanıyor → Yazılar okunuyor → Bitti')
- [ ] OCR metni düzenlenebilir `st.text_area` (varsayılan = OCR sonucu); güven rozeti; motor seçimi (EasyOCR/Tesseract) ve 'Yeniden oku'
- [ ] Aynı görsel için sonucu `session_state`'te sakla (rerun'da tekrar OCR yok; dosya hash'i anahtar)
- [ ] Kaydetme işlemi tek transaction: `memory_items` + `ocr_extractions` + `memory_fts` (+ embedding kancası, Faz 8'de bağlanır)

**Bağlantı özeti (`app/services/link_fetcher.py`)**
- [ ] `fetch_summary(url)`: şema kontrolü, DNS çözümü, **özel/loopback/link-local IP reddi**, yönlendirmede yeniden kontrol (en çok 3), zaman aşımı 3 sn, gövde ≤ 1 MB
- [ ] BeautifulSoup4: `<title>`, `og:title`, `meta description` → kısa özet (≤ 300 karakter); hepsi kaçışlanmış düz metin
- [ ] Çevrimdışı/başarısız → boş alan + 'Başlığı elle girebilirsin' (kayıt engellenmez)
- [ ] Testler: `http://127.0.0.1`, `http://169.254.169.254`, `file://`, yönlendirme ile iç ağa gidiş, büyük yanıt, zaman aşımı (mock)

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** SSRF koruması bu fazın ana güvenlik işi; link çekme dışında ağ yok. Çekilen başlık/özet escape edilir ve uzunluk sınırlanır. OCR metni de güvenilmez veri.
- **Performans ve Hız:** OCR sonucu önbelleklenir (hash); link çekme 3 sn üst sınır; UI bloklanmaz (spinner) ve en kötü durumda kullanıcı beklemeden elle girebilir.
- **Kullanıcı Deneyimi:** OCR sırasında ilerleme metni, düşük güven uyarısı, 'Yeniden oku' ve 'Metni temizle' eylemleri; link alanında çevrimdışı durum mesajı.
- **Front-End Tasarım Kalitesi:** Mockup fig5: solda önizleme + sağda OCR metni; güven rozeti tasarım bileşeniyle; 1280/390 px ekran görüntüleri `docs/screens/faz-07-*.png`.

## Bitti sayılır (DoD)
- [ ] Görsel yükle → OCR metni düzenlenebilir görünür → kaydedince DB + FTS'te
- [ ] Link özeti çalışıyor, SSRF testleri geçiyor
- [ ] Aynı görselde OCR tekrar çalışmıyor
- [ ] Ekran görüntüleri alındı

## Git
- Dal: `faz/07-ocr-onizleme-link` · Issue/Milestone: "Faz 07 — Canlı OCR Önizleme ve Bağlantı Özeti"
- Örnek commit'ler: `feat(ui): canlı OCR önizleme`, `feat(link): SSRF korumalı özet çekme`, `test(link): iç ağ saldırı senaryoları`
- Bitişte: PR `[Faz 07] Canlı OCR Önizleme ve Bağlantı Özeti` → CI yeşil → squash merge → `git tag faz-07-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
