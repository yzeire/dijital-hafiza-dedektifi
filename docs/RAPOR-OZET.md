# Rapor Özeti (kaynak: Dijital Hafıza Dedektifi Proje Raporu)
**Amaç:** Dosya adını hatırlamadan, hatırlanan ipucunu günlük dille yazarak ekran görüntüsü/not/bağlantı bulma. %100 yerel.
**Ekip:** Beyza Betül Demir (OCR, embedding, hibrit arama) · Melike Sude Tekin (Streamlit UI, SQLite, entegrasyon).
**Süre:** 3 hafta / 21 gün. MVP Gün 14. Çıktı: çalışan yerel prototip v1.0.

## Kapsam (dahil)
Manuel PNG/JPG/WEBP (≤ 10 MB) / not / link ekleme · OCR (EasyOCR/Tesseract) + düzenlenebilir önizleme · çok dilli anlamsal arama
(MiniLM) + FTS5 hibrit (0,75/0,25) + TF-IDF yedek · tarih/tür/etiket filtresi · sonuç kartı + detay · JSON dışa aktarma · kalıcı silme.
## Kapsam dışı
Galeri/mesaj otomatik tarama · bulut/hesap/senkron · PDF/Word/ses/video · el yazısı/nesne/yüz (CLIP) · mobil/eklenti.

## Fonksiyonel isterler
FR-01 İçerik ekleme · FR-02 OCR + düzenleme · FR-03 384-D vektör indeksleme (BLOB) · FR-04 doğal dille arama (kosinüs+FTS5) ·
FR-05 TF-IDF yedek mod · FR-06 sonuç kartları + detay · FR-07 tarih/tür/etiket filtresi · FR-08 düzenleme (vektör yenileme), JSON dışa aktarma, kalıcı silme.

## Başarı ölçütleri (Tablo 10.1)
Top-3 ≥ %80 (30 sorgu) · bulma süresi ≥ %40 kısalma (10–15 kişi) · OCR ≥ %88 karakter doğruluğu, < 4 sn · hibrit < 500 ms / TF-IDF < 250 ms (500 kayıt) · SUS ≥ 80.

## Veritabanı (Tablo 6.1)
`memory_items`, `ocr_extractions` (item_id UNIQUE), `item_embeddings` (384-D BLOB, text_hash), `tags`, `item_tags` (bileşik PK) + `memory_fts` (FTS5).
Görseller: `docs/assets/` (fig1 akış, fig2 use case, fig3 sıralama, fig4–6 mockup, fig7 ER, fig8 mimari, fig9 Gantt).

## Riskler
Düşük kaliteli ekran görüntüsünde OCR hatası (ön işleme + düzenlenebilir metin) · kısa Türkçe sorguda vektör sapması (hibrit skor) ·
model boyutu/RAM (cache_resource, TF-IDF yedek) · kapsam kayması (Gün 14 MVP sınırı) · çevrimdışı link çekme (3 sn zaman aşımı, elle giriş).

## Görsel kimlik
Derin indigo #2D2A5E · sıcak kehribar #D96B27 · adaçayı yeşili #1D7A5F. Üç ekran: Ana/Arama, İçerik Ekle + Canlı OCR, Arşiv + Gizlilik.
