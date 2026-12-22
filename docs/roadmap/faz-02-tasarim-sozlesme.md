# Faz 02 — Tasarım Sistemi ve Servis Sözleşmeleri
**Gün:** Gün 1–2 · **Sorumlu:** Beyza & Melike · **Dal:** `faz/02-tasarim-sozlesme` · **Ön koşul:** Faz 01 tamam

## Hedef
Kod yazmadan önce görsel dili (token'lar) ve katmanlar arası arayüzleri (sözleşmeler) kilitlemek; sonraki fazların paralel ilerlemesini sağlamak.

## TODO

**Tasarım**
- [x] `docs/assets/` içindeki rapor görsellerini incele (özellikle fig4/5/6 mockup, fig7 ER, fig8 mimari)
- [x] `docs/DESIGN.md`: renk, tipografi ölçeği, boşluk, yarıçap, gölge, durumlar (hover/focus/disabled/loading) — `04-frontend-tasarim` kuralındaki değerler
- [x] `app/ui/theme.py` (token sabitleri) + `app/ui/styles.css` (CSS değişkenleri; harici font/CDN yok) + `inject_styles()` yardımcı fonksiyonu
- [x] 3 ekranın bileşen envanteri: Ana/Arama, İçerik Ekle, Arşiv/Gizlilik → hangi bileşen nerede kullanılır tablosu

**Sözleşmeler (`app/core/contracts.py`, `app/core/models.py`)**
- [x] Veri modelleri (dataclass, `frozen=True`): `MemoryItem`, `OcrResult(text, confidence, engine, lang)`, `SearchFilters(date_from, date_to, types, tags)`, `SearchHit(item, score, semantic, lexical, snippet)`
- [x] Protocol'ler: `IOCREngine.extract(image: Image) -> OcrResult`, `IEmbedder.embed(texts) -> ndarray`, `ISearchEngine.search(query, filters, k) -> list[SearchHit]`
- [x] Hata sınıfları: `ValidationError`, `OcrError`, `ModelNotReadyError`, `StorageError` (kullanıcı mesajı alanı ile)
- [x] Sahte (fake) uygulamalar: `FakeOCREngine`, `FakeEmbedder` (deterministik) — UI ve testler model olmadan çalışsın
- [x] `normalize_tr()` (casefold + Türkçe İ/ı + NFC) ve birim testleri

**Karar kaydı**
- [x] `docs/ADR/0001-mimari.md`: katmanlar, neden Streamlit+SQLite+NumPy; `0002-hibrit-skor.md`: 0.75/0.25

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Sözleşmelerde girdi doğrulama sorumluluğu belirlenir (servis girişinde doğrula); hata mesajlarında dosya yolu/stack trace sızdırma yok.
- **Performans ve Hız:** Sözleşme, vektör matrisi için `float32` ve normalize varsayımını yazılı hale getirir; toplu (`batch`) embed imzası zorunlu.
- **Kullanıcı Deneyimi:** Hata sınıflarının `user_message` alanı sade Türkçe; UI doğrudan gösterebilir.
- **Front-End Tasarım Kalitesi:** Token dosyaları tek kaynak; sonraki fazlarda sihirli renk/ölçü kullanılmayacak. `docs/DESIGN.md` mockup'larla birebir uyumlu.

## Bitti sayılır (DoD)
- [x] Sözleşme ve sahte uygulamalar testli
- [x] Token'lar `theme.py` + CSS'te
- [x] ADR'ler yazıldı
- [x] Boş Streamlit sayfası tema ile doğru renkte açılıyor (ekran görüntüsü `docs/screens/faz-02-*.png`)

## Git
- Dal: `faz/02-tasarim-sozlesme` · Issue/Milestone: "Faz 02 — Tasarım Sistemi ve Servis Sözleşmeleri"
- Örnek commit'ler: `feat(core): veri modelleri ve servis sözleşmeleri`, `feat(ui): tasarım token'ları`, `test(core): normalize_tr`
- Bitişte: PR `[Faz 02] Tasarım Sistemi ve Servis Sözleşmeleri` → CI yeşil → squash merge → `git tag faz-02-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
