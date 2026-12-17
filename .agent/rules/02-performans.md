<!-- Antigravity: Always On -->
> İlke 2 — Performans ve Hız: bütçeler, önbellek, vektör aramaya dair kurallar

# İlke 2 — Performans ve Hız

## Bütçeler (rapor Tablo 10.1; aşılırsa faz bitmez)
| Ölçüt | Hedef |
|---|---|
| Hibrit arama, 500 kayıt | < 500 ms |
| TF-IDF yedek arama | < 250 ms |
| OCR (ortalama) | < 4 sn / görsel |
| Vektör benzerliği (500×384) | < 10 ms |
| Soğuk açılış (modelsiz arayüz) | < 3 sn; model yüklemesi ilk aramada, spinner ile |

## Kurallar
- Ölç, sonra optimize et: `scripts/bench.py` (500 sentetik kayıt, 20 tekrar, p50/p95) çıktısını `docs/PERF.md`'ye yaz.
- Modeller (EasyOCR Reader, SentenceTransformer, TF-IDF vektörleyici) `@st.cache_resource` ile **bir kez** yüklenir; `rerun`
  içinde yeniden oluşturma yok. EasyOCR `gpu=False`, diller `["tr","en"]`.
- Embedding vektörleri `float32`, **L2-normalize** saklanır → kosinüs = nokta çarpımı. Arama için tüm matris bellekte
  (`np.ndarray` N×384) tutulur; kayıt ekleme/silme/düzenlemede matris geçersiz kılınır (sürüm sayacı) ve tembel yeniden yüklenir.
- Embedding üretimi toplu (`encode(batch_size=32)`); `text_hash` değişmediyse yeniden hesaplama.
- OCR öncesi görseli en uzun kenar ≤ 1600 px'e indir; küçük görseli (< 600 px) büyüt; gri tonlama + otomatik kontrast.
- SQLite: WAL, `busy_timeout`, `idx_items_type_date`; tarih/tür/etiket filtreleri **SQL'de** uygulanır, sonra yalnızca aday
  kayıtlar için skor hesaplanır. Sonuç sayfalama (10'ar) — tüm sonuçları aynı anda render etme.
- Küçük resimler yükleme anında üretilir (en çok 320 px); listelerde asıl görseli değil küçük resmi göster.
- `st.cache_data` yalnızca saf fonksiyonlarda; anahtar olarak veri sürüm sayacı kullan. `st.session_state` ile gereksiz tekrar yok.
- Arayüz iş parçacığını bloklayan işler (OCR, ilk model yükü) `st.spinner`/`st.status` içinde; kullanıcıya süre beklentisi göster.
- Döngü içinde SQL çalıştırma (N+1) yok; JOIN veya toplu sorgu kullan.
- Önbellek anahtarı/boyut sınırı belirle; sınırsız bellek büyümesi yok.

## Faz bitirirken kontrol
[ ] Bütçeler ölçüldü mü? [ ] Cache doğru mu? [ ] N+1 yok mu? [ ] Bench çıktısı PERF.md'de mi?
