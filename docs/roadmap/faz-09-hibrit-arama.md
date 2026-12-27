# Faz 09 — Hibrit Arama Motoru ve TF-IDF Yedek
**Gün:** Gün 11–14 · **Sorumlu:** Beyza · **Dal:** `faz/09-hibrit-arama` · **Ön koşul:** Faz 08 tamam

## Hedef
Kosinüs + FTS5 hibrit skorlayan, filtrelenebilir ve model kapalıyken TF-IDF'e düşen arama motoru (FR-04, FR-05).

## TODO

**Arama (`app/services/search/`)**
- [x] `VectorIndex`: tüm vektörler tek N×384 `float32` matris (bellek), sürüm sayacıyla geçersiz kılma, tembel yükleme
- [x] Ön filtre SQL'de (tarih/tür/etiket) → aday `item_id` kümesi → yalnızca adaylar için skor
- [x] Anlamsal skor: `matris @ q` (normalize → kosinüs); FTS5 skoru: `bm25()` → min–max ile 0–1
- [x] Hibrit: `0.75·semantic + 0.25·lexical`; ağırlık ve **eşik** `config.py`'de; eşik altı sonuçlar elenir; Top-K (varsayılan 10) + sayfalama
- [x] `snippet()`: eşleşen metin özeti (kaçışlanmış); `matched_in` bilgisi (başlık/not/OCR)
- [x] `TfidfSearchEngine(ISearchEngine)`: scikit-learn (`word` + `char_wb` 3–5 n-gram, `normalize_tr`), model kapalı/hatalıysa otomatik devreye girer; arayüze mod bilgisi döner

**Sorgu işleme**
- [x] `sanitize_fts_query()` + boş/çok kısa sorgu kuralı; Türkçe stop-word'leri çıkar ('geçen', 'arkadaşımın', 'önerdiği' gibi bağlayıcı kelimeler lexical skorda zayıflatılır)
- [x] İsteğe bağlı (kapsamı büyütme, yalnızca vakit kalırsa): 'geçen ay/hafta/dün/bugün' ifadelerinden otomatik tarih ipucu — filtre olarak değil, skor artırıcı olarak

**Ölçüm ve test**
- [x] `scripts/bench.py`: 500 sentetik kayıt üzerinde hibrit (< 500 ms) ve TF-IDF (< 250 ms) p50/p95
- [x] `tests/eval/queries_tr.json`: 30 Türkçe doğal dil sorgusu + beklenen kayıt etiketleri (sentetik veri seti, `seed_synthetic` ile uyumlu); `scripts/eval_top3.py` Top-3 isabet oranı (hedef ≥ %80)
- [x] Birim testler: filtre doğruluğu, eşik, boş sonuç, model kapalıyken TF-IDF'e düşme, FTS enjeksiyon dizeleri

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** FTS sorgusu daima sanitize; filtre parametreleri izin listesiyle; snippet HTML'e ham basılmaz; arama girdisi loglanmaz.
- **Performans ve Hız:** Bu fazın ana performans işi: matris çarpımı + ön filtre + önbellek; bütçeler ölçülüp `docs/PERF.md`'ye yazılır. Aday kümede tam matris kopyası yapma (index dizisiyle dilimle).
- **Kullanıcı Deneyimi:** Sonuç yoksa yönlendirici mesaj verisi (genel ifade dene/filtre temizle); mod ('Anlamsal' / 'Hızlı yedek') kullanıcıya gösterilebilir bilgi olarak döner.
- **Front-End Tasarım Kalitesi:** UI yok; ancak `SearchHit` alanları Faz 10 kartıyla birebir (benzerlik % = yuvarlanmış hibrit skor).

## Bitti sayılır (DoD)
- [x] Hibrit < 500 ms, TF-IDF < 250 ms (500 kayıt)
- [x] Sentetik 30 sorguda Top-3 ≥ %80 (veya sapma + iyileştirme notu)
- [x] Model kapalıyken kesintisiz TF-IDF
- [x] Testler yeşil
- [x] `docs/PERF.md` güncel

## Git
- Dal: `faz/09-hibrit-arama` · Issue/Milestone: "Faz 09 — Hibrit Arama Motoru ve TF-IDF Yedek"
- Örnek commit'ler: `feat(search): vektör indeksi ve hibrit skor`, `feat(search): TF-IDF yedek mod`, `test(search): Top-3 değerlendirme`
- Bitişte: PR `[Faz 09] Hibrit Arama Motoru ve TF-IDF Yedek` → CI yeşil → squash merge → `git tag faz-09-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
