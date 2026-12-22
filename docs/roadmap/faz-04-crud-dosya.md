# Faz 04 — CRUD Katmanı ve Güvenli Dosya Depolama
**Gün:** Gün 5–6 · **Sorumlu:** Melike · **Dal:** `faz/04-crud-dosya` · **Ön koşul:** Faz 03 tamam

## Hedef
Kayıt ekleme/okuma/güncelleme/silme ve görsel dosyalarının güvenli saklanması (FR-01, FR-08'in temeli).

## TODO

**Repository'ler (`app/db/repositories/`)**
- [x] `ItemRepository`: create/get/list(filters, limit, offset)/update/delete; `TagRepository`; `OcrRepository`; `EmbeddingRepository` (BLOB oku/yaz, `text_hash`)
- [x] Filtre sorgusu: tarih aralığı + tür + etiket (JOIN `item_tags`) tek SQL'de; sonuç sayısı için `count()`
- [x] Etiket normalizasyonu: `#kafe` biçimi, küçük harf, tekrarsız, en çok 10 etiket/kayıt

**Dosya yönetimi (`app/services/storage.py`)**
- [x] `validate_image(bytes)`: boyut ≤ 10 MB, `Image.verify()`, format PNG/JPEG/WEBP, piksel üst sınırı, bozuk dosya reddi
- [x] `save_image()`: UUID adı, EXIF/GPS temizliği, `data/uploads/` altına yazma, 320 px küçük resim → `data/thumbs/`
- [x] `safe_path()`: `resolve()` ile `data/uploads/` dışına çıkışı engelle
- [x] `delete_item_files()`: dosya + küçük resim; kayıt silme tek işlemde DB + dosya tutarlılığı

**Servis (`app/services/items_service.py`)**
- [x] `add_screenshot / add_note / add_link` (henüz OCR/embedding kancaları `Protocol` ile bağlı, sahte uygulamalarla çalışır)
- [x] Alan doğrulama: başlık zorunlu (≤ 120 karakter), not ≤ 5000, tarih ISO-8601, URL şeması kontrolü

**Test**
- [x] Sahte uzantılı dosya (exe→png), 11 MB dosya, bozuk PNG, `../` içeren ad, decompression bomb örneği (küçük sentetik), cascade silme, güncelleme

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Bu fazın can alıcı kısmı: yükleme doğrulama + path traversal + EXIF temizliği + parametreli SQL. Güvenlik testleri `tests/unit/test_storage_security.py` içinde.
- **Performans ve Hız:** Küçük resim yükleme anında üretilir; liste sorguları N+1 içermez; büyük dosya doğrulaması bellek dostu (akışsız tek okuma ≤ 10 MB).
- **Kullanıcı Deneyimi:** `user_message` ile anlaşılır hata: 'Bu dosya okunamadı. PNG, JPG veya WEBP (en çok 10 MB) yükleyebilirsin.'
- **Front-End Tasarım Kalitesi:** UI yok; ancak hata/başarı mesajları Faz 5 bileşenleriyle uyumlu sabitlerde (`app/ui/messages.py`) tutulur.

## Bitti sayılır (DoD)
- [x] Tüm CRUD testleri yeşil
- [x] Güvenlik testleri (6 saldırı örneği) geçiyor
- [x] Silme: dosya + küçük resim + DB + FTS temizleniyor
- [x] Kapsam ≥ %70 (`app/db`, `app/services`)

## Git
- Dal: `faz/04-crud-dosya` · Issue/Milestone: "Faz 04 — CRUD Katmanı ve Güvenli Dosya Depolama"
- Örnek commit'ler: `feat(db): repository katmanı`, `feat(storage): güvenli görsel kaydı`, `test(storage): saldırı senaryoları`
- Bitişte: PR `[Faz 04] CRUD Katmanı ve Güvenli Dosya Depolama` → CI yeşil → squash merge → `git tag faz-04-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
