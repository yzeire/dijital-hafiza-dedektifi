<!-- Antigravity: Glob / Model Decision (app/**/*.py,app/**/*.css,.streamlit/*) -->
> İlke 4 — Front-End Tasarım Kalitesi: tasarım sistemi, bileşenler, görsel doğrulama

# İlke 4 — Front-End Tasarım Kalitesi
Amaç: "varsayılan Streamlit" değil, kendine ait kimliği olan, tutarlı ve cilalı bir arayüz. Rapordaki 3 mockup
(`docs/assets/fig4_mockup_search.png`, `fig5_mockup_upload.png`, `fig6_mockup_archive.png`) görsel referanstır; düzenine sadık kal.

## Tasarım token'ları (tek kaynak: `app/ui/theme.py` + `app/ui/styles.css`; sihirli renk/ölçü yok)
- Renk: indigo `#2D2A5E` (birincil/başlık) · kehribar `#D96B27` (vurgu/CTA) · adaçayı `#1D7A5F` (başarı/not) ·
  yüzey `#FFFFFF`, zemin `#F6F5FB`, metin `#1B1A2E`, ikincil metin `#5B5A73`, kenarlık `#E3E1F0`, uyarı `#B7791F`, hata `#C0392B`.
- Tür renkleri: Görsel = indigo, Not = adaçayı, Bağlantı = kehribar (ikon + metinle birlikte).
- Tipografi: **sistem yazı tipi yığını** (`ui-sans-serif, system-ui, "Segoe UI", Roboto, sans-serif`) — harici font/CDN YASAK
  (gizlilik). Ölçek: 12 / 14 / 16 / 20 / 28 / 36 px; satır yüksekliği 1.5 (gövde), 1.2 (başlık). En çok 2 ağırlık (400, 600).
- Boşluk: 4/8 px ızgara (4, 8, 12, 16, 24, 32, 48). Köşe yarıçapı 12 px (kart), 8 px (girdi/düğme), 999 px (rozet).
- Gölge: tek hafif gölge (`0 1px 2px rgba(45,42,94,.08), 0 4px 12px rgba(45,42,94,.06)`); kart üstünde hover'da hafif yükselme.

## Bileşen kütüphanesi (`app/ui/components/`)
`result_card`, `type_badge`, `similarity_pill` (benzerlik % + ince ilerleme çubuğu), `tag_chip`, `empty_state`,
`ocr_confidence_badge`, `page_header`, `privacy_notice`. Her bileşen saf fonksiyon: veri alır, escape edilmiş HTML/Streamlit döndürür.
Bileşenler tek yerde tanımlı; ekranlarda kopyala-yapıştır stil yok.

## Kalite çıtası
- Hiyerarşi net: sayfa başlığı → bölüm → kart. Bir ekranda tek birincil (kehribar) eylem.
- Hizalama ve boşluk tutarlı; kartlar eşit yükseklik/ritim; uzun metin `line-clamp` ile kesilir, taşma yok.
- Etkileşim durumları tasarlı: hover, focus-visible (görünür odak halkası), disabled, loading.
- Koyu zemin üstünde metin kontrastı ≥ 4.5:1 (büyük metin ≥ 3:1). Emoji yerine tutarlı ikon seti kullanılacaksa yerel SVG; emoji kullanılırsa her yerde aynı.
- Streamlit varsayılan öğelerini (menü, footer, ham başlıklar) gerektiğinde CSS ile gizle/yeniden biçimlendir; ama erişilebilirliği bozma.
- Sade ve ferah: gereksiz kenarlık, gradyan, süs yok. Beyaz alan tasarımın parçasıdır.

## Görsel doğrulama (zorunlu, UI içeren her faz)
1. Uygulamayı çalıştır. 2. Tarayıcı aracı / Playwright ile 1280×800 ve 390×844 ekran görüntüsü al (`docs/screens/faz-XX-*.png`).
3. Mockup ile karşılaştır; hizalama, taşma, kontrast, boş durum, hata durumu kontrol et. 4. Sorun varsa düzeltip tekrar al.
Ekran görüntüsünde gerçek kişisel veri olmasın (sentetik örnekler).

## Faz bitirirken kontrol
[ ] Token dışı renk/ölçü yok mu? [ ] Bileşenler yeniden kullanılıyor mu? [ ] 1280 ve 390 px ekran görüntüsü alındı mı? [ ] Mockup'a uyuyor mu?
