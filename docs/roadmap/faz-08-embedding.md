# Faz 08 — Embedding Servisi ve İndeksleme
**Gün:** Gün 8–11 · **Sorumlu:** Beyza · **Dal:** `faz/08-embedding` · **Ön koşul:** Faz 07 tamam

## Hedef
Çok dilli 384-D vektörleri yerelde üretip SQLite BLOB olarak saklamak (FR-03).

## TODO

**Servis (`app/services/embedding.py`)**
- [ ] `SentenceTransformerEmbedder(IEmbedder)`: `paraphrase-multilingual-MiniLM-L12-v2`, `revision` sabitle (hash'i `docs/TECH-STACK.md`'ye yaz), CPU
- [ ] `embed(texts)`: toplu (`batch_size=32`), `float32`, **L2-normalize**, boyut = 384 doğrulaması
- [ ] `build_index_text(item)`: başlık + kullanıcı notu + bağlantı özeti + OCR metni (uzunluk sınırı; `normalize_tr` değil — model ham metni sever, normalizasyon yalnızca FTS/TF-IDF için)
- [ ] `text_hash` (SHA-256): değişmemişse yeniden embed etme
- [ ] Model durumları: `NOT_DOWNLOADED / LOADING / READY / FAILED`; ilk indirme için kullanıcı bilgilendirme akışı; indirme sonrası çevrimdışı mod doğrulaması

**Depolama ve bağlama**
- [ ] `EmbeddingRepository.upsert(item_id, model_name, vec)`: `np.float32.tobytes()` ↔ `frombuffer`
- [ ] `items_service` kaydetme/güncelleme/silme akışına embedding adımını bağla (aynı işlem veya hata olursa kayıt TF-IDF için işaretlenir)
- [ ] `scripts/reindex_all.py`: tüm kayıtları (yeniden) indeksler, ilerleme çubuğu

**Test**
- [ ] Boyut=384, norm≈1, aynı metin→aynı vektör, Türkçe benzer cümleler > alakasız cümleler (kafe/restoran vs ders notu), `text_hash` atlaması, BLOB gidiş-dönüş

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Model yalnızca resmi kaynaktan sabit revizyonla indirilir; `trust_remote_code=False`; indirme sonrası `HF_HUB_OFFLINE=1`; BLOB boyutu doğrulanır (bozuk veri → yeniden indeksle).
- **Performans ve Hız:** `@st.cache_resource` ile tek yükleme; toplu encode; `text_hash` ile gereksiz hesap yok; 500 kayıt reindex süresi ölçülüp `docs/PERF.md`'ye yazılır.
- **Kullanıcı Deneyimi:** İlk model indirmesinde 'Bir kerelik hazırlık (≈ 470 MB), sonra tamamen çevrimdışı' açıklaması + ilerleme; model hazır değilse arama TF-IDF ile devam eder (Faz 9).
- **Front-End Tasarım Kalitesi:** Model durum rozeti (Hazır / Hazırlanıyor / Yedek mod) bileşeni; token renkleriyle.

## Bitti sayılır (DoD)
- [ ] Gerçek model ile test geçiyor (`slow` işaretli)
- [ ] Kayıt eklenince embedding oluşuyor, güncellemede yenileniyor
- [ ] `reindex_all.py` çalışıyor
- [ ] Revizyon hash'i kayıtlı

## Git
- Dal: `faz/08-embedding` · Issue/Milestone: "Faz 08 — Embedding Servisi ve İndeksleme"
- Örnek commit'ler: `feat(embedding): MiniLM servis ve normalizasyon`, `feat(db): vektör BLOB deposu`, `feat(scripts): reindex_all`
- Bitişte: PR `[Faz 08] Embedding Servisi ve İndeksleme` → CI yeşil → squash merge → `git tag faz-08-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
