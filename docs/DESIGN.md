# Tasarım Sistemi — Dijital Hafıza Dedektifi

Bu belge, uygulamanın tüm ekranlarında kullanılacak görsel dili, tasarım token'larını, etkileşim durumlarını ve bileşen envanterini tanımlar. Görsel referanslar: `docs/assets/fig4_mockup_search.png`, `fig5_mockup_upload.png`, `fig6_mockup_archive.png`.

> **Tek kaynak ilkesi:** Tüm renk, tipografi, boşluk ve gölge değerleri `app/ui/theme.py` ve `app/ui/styles.css` içinde tanımlanır. Ekran ve bileşen kodlarında sihirli renk veya ölçü kullanılmaz.

---

## 1. Renk Paleti

| Token Adı | Hex | Kullanım Alanı |
|---|---|---|
| `--color-primary` | `#2D2A5E` | Birincil marka rengi (derin indigo), başlıklar, üst çubuk, Görsel türü rozeti |
| `--color-accent` | `#D96B27` | Vurgu ve birincil eylem (sıcak kehribar CTA düğmeleri), aktif sekme, Bağlantı türü rozeti |
| `--color-secondary` | `#1D7A5F` | İkincil vurgu ve başarı (adaçayı yeşili), yüksek OCR güveni, Not türü rozeti |
| `--color-bg` | `#F6F5FB` | Sayfa zemini (açık lila-gri) |
| `--color-surface` | `#FFFFFF` | Kart ve panel yüzeyi |
| `--color-surface-muted` | `#F0EEF8` | İkincil/vurgulu kart arka planı (ör. eşleşen kavram kutusu) |
| `--color-text` | `#1B1A2E` | Ana metin |
| `--color-text-muted` | `#5B5A73` | İkincil metin, açıklamalar, altbilgi |
| `--color-border` | `#E3E1F0` | Kart, girdi ve ayırıcı kenarlıkları |
| `--color-warning` | `#B7791F` | Uyarı durumu, orta OCR güveni |
| `--color-danger` | `#C0392B` | Hata durumu ve kalıcı silme eylemi |

### Kontrast (WCAG AA)
- `#1B1A2E` metin `#FFFFFF` ve `#F6F5FB` üstünde ≥ 13:1 kontrast sağlar.
- `#FFFFFF` metin `#2D2A5E` üstünde ≥ 11:1 kontrast sağlar.
- `#FFFFFF` metin `#D96B27` ve `#1D7A5F` üstünde büyük/kalın (600) düğme ve rozetlerde ≥ 3.5:1–4.5:1 aralığındadır; küçük metinlerde koyu indigo/ana metin tercih edilir.

---

## 2. Tipografi

- **Yazı tipi yığını:** `ui-sans-serif, system-ui, "Segoe UI", Roboto, sans-serif`
- **Gizlilik kuralı:** Harici font veya CDN yüklemesi **yasaktır** (yalnızca yerel sistem yazı tipleri).
- **Ağırlıklar:** En çok 2 ağırlık: `400` (normal) ve `600` (yarı kalın / başlık ve vurgu).
- **Satır yüksekliği:** Gövde metinleri `1.5`, başlıklar `1.2`.

| Token | Boyut | Kullanım |
|---|---|---|
| `--font-xs` | `12px` | Altbilgi, rozet içi, yardımcı etiketler |
| `--font-sm` | `14px` | İkincil metin, kart alt bilgisi, filtre etiketleri |
| `--font-base` | `16px` | Gövde metni, girdi alanları, kart açıklaması |
| `--font-lg` | `20px` | Bölüm başlıkları, kart başlıkları |
| `--font-xl` | `28px` | Sayfa başlıkları (`Hatırladığın İpucuyla Ara`) |
| `--font-2xl` | `36px` | Büyük boş durum / karşılama başlığı |

---

## 3. Boşluk, Yarıçap ve Gölge

### Boşluk Izgarası (4 / 8 px)
`--space-1: 4px`, `--space-2: 8px`, `--space-3: 12px`, `--space-4: 16px`, `--space-6: 24px`, `--space-8: 32px`, `--space-12: 48px`.

### Köşe Yarıçapı
- `--radius-card`: `12px` (sonuç kartları, paneller, önizleme kutuları)
- `--radius-control`: `8px` (metin girdileri, düğmeler, seçim kutuları)
- `--radius-pill`: `999px` (tür rozetleri, etiket çipleri, benzerlik hapı)

### Gölge
- `--shadow-card`: `0 1px 2px rgba(45, 42, 94, 0.08), 0 4px 12px rgba(45, 42, 94, 0.06)`
- `--shadow-card-hover`: `0 4px 8px rgba(45, 42, 94, 0.12), 0 8px 20px rgba(45, 42, 94, 0.08)`

---

## 4. Etkileşim Durumları

| Durum | Görsel Davranış |
|---|---|
| **Hover** | Kartlarda `translateY(-1px)` ve `--shadow-card-hover`; düğmelerde hafif opaklık/renk koyulaşması |
| **Focus-visible** | Tüm etkileşimli öğelerde `2px solid #D96B27` odak halkası + `2px` offset (klavye erişilebilirliği) |
| **Disabled** | `opacity: 0.55`, `cursor: not-allowed`, gölge ve hover yükselmesi kapalı |
| **Loading** | Streamlit `st.spinner(...)` + açıklayıcı sade Türkçe mesaj (ör. *"OCR metni çıkarılıyor..."*) |

---

## 5. Üç Ekranın Bileşen Envanteri

Ortak bileşenler `app/ui/components/` altında saf fonksiyonlar olarak tanımlanır ve tüm HTML çıktıları `html.escape()` ile temizlenir.

| Bileşen | Ana / Arama (`fig4`) | İçerik Ekle (`fig5`) | Arşiv & Gizlilik (`fig6`) | Görevi |
|---|---|---|---|---|
| `page_header` | ✅ | ✅ | ✅ | Üst başlık + alt açıklama |
| `privacy_notice` | Altbilgi | Sol panel kutusu | Sol panel kutusu | "%100 yerel, otomatik tarama yok" güvencesi |
| `type_badge` | ✅ | Sekme/tür seçici | Liste ve detay | Ekran Görüntüsü (indigo) / Not (adaçayı) / Bağlantı (kehribar) |
| `similarity_pill` | ✅ | — | — | `%91 Eşleşme` + ince ilerleme çubuğu |
| `tag_chip` | ✅ | Etiket önizleme | Sol panel filtre + detay | `#kafe`, `#ders` gibi tıklanabilir/salt okunur etiketler |
| `result_card` | ✅ | — | Sol liste kartı | Başlık, tarih, kırpılmış özet (`line-clamp`), rozet, `Kaydı Aç →` |
| `ocr_confidence_badge` | — | ✅ | Detay görünümü | `EasyOCR • %94` güven rozeti |
| `empty_state` | Sonuç yok / ilk açılış | Dosya seçilmedi | Arşiv boş | Yönlendirici ikon, sade mesaj ve tek eylem düğmesi |
