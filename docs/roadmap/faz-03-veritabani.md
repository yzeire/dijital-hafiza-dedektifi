# Faz 03 — Veritabanı Şeması ve Migrasyon
**Gün:** Gün 3–4 · **Sorumlu:** Melike · **Dal:** `faz/03-veritabani` · **Ön koşul:** Faz 02 tamam

## Hedef
Rapor Bölüm 6'daki 5 tablolu 3NF şemayı + FTS5 indeksini, sürümlü migrasyonla ve testle kurmak.

## TODO

**Şema (`app/db/schema.sql` veya `migrations/0001_init.sql`)**
- [x] Rapor Kod 6.1 DDL'i temel al; **Tablo 6.1'deki eksik sütunları tamamla** (DDL özetlenmiş): `ocr_extractions.language_code`, `item_embeddings.vector_dim/updated_at`, `tags`, `item_tags`
- [x] `PRAGMA foreign_keys=ON; PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000`
- [x] Kısıtlar: `CHECK(item_type IN (...))`, `UNIQUE(item_id)` (ocr), `UNIQUE(item_id, model_name)` (embedding), bileşik PK (item_tags), `ON DELETE CASCADE`
- [x] `memory_fts` (FTS5; `tokenize='unicode61 remove_diacritics 2'`): `item_id UNINDEXED, title, content_text, user_note, ocr_text` — arama metni `normalize_tr` ile indekslenir
- [x] İndeksler: `idx_items_type_date(item_type, record_date)`, `idx_item_tags_tag(tag_id)`

**Altyapı**
- [x] `app/db/connection.py`: bağlantı fabrikası (row_factory, pragma'lar), bağlam yöneticisi, işlem (transaction) yardımcısı
- [x] `app/db/migrate.py`: `PRAGMA user_version` ile sürümlü migrasyon çalıştırıcı; uygulama açılışında otomatik
- [x] `app/db/fts.py`: `reindex_fts(item_id)` ve `delete_fts(item_id)` — FTS satırı, `memory_items` + `ocr_extractions` birleşiminden üretilir (aynı işlemde)
- [x] `scripts/seed_synthetic.py`: N adet sentetik (gerçek olmayan) kayıt üretir (varsayılan 500; Faz 9/12 için)

**Test**
- [x] Şema oluşturma, CHECK ihlali, FK cascade, UNIQUE ihlali, FTS eşleşmesi (Türkçe karakterli: 'İstanbul', 'kafe', 'çay')
- [x] Migrasyon idempotent (iki kez çalışınca hata yok)

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Tüm erişim parametreli; `fts.py`'de MATCH girdisi için `sanitize_fts_query()` (tırnak/operatör kaçışı) yazılır ve test edilir.
- **Performans ve Hız:** WAL + gerekli indeksler; `EXPLAIN QUERY PLAN` ile tür/tarih filtresinin indeks kullandığı doğrulanır; `seed_synthetic` 500 kaydı < 5 sn'de üretir.
- **Kullanıcı Deneyimi:** Migrasyon hatasında kullanıcıya anlaşılır mesaj ve `data/` yedeği önerisi (ham SQL hatası gösterme).
- **Front-End Tasarım Kalitesi:** Bu faz UI içermez; ekran görüntüsü gerekmez. (Faz 5'te kullanılacak veri durumu tanımları hazır olsun.)

## Bitti sayılır (DoD)
- [x] Şema Tablo 6.1 ile birebir
- [x] Migrasyon + FTS testleri yeşil
- [x] `seed_synthetic.py` çalışıyor
- [x] ER çıktısı rapordaki Şekil 6.1 ile uyumlu

## Git
- Dal: `faz/03-veritabani` · Issue/Milestone: "Faz 03 — Veritabanı Şeması ve Migrasyon"
- Örnek commit'ler: `feat(db): 5 tablo ve FTS5 şeması`, `feat(db): sürümlü migrasyon`, `test(db): FK cascade ve FTS`
- Bitişte: PR `[Faz 03] Veritabanı Şeması ve Migrasyon` → CI yeşil → squash merge → `git tag faz-03-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
