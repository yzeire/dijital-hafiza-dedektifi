# Faz 10 — Arama Arayüzü, Sonuç Kartları, Filtreler ve Detay
**Gün:** Gün 9–15 · **Sorumlu:** Melike · **Dal:** `faz/10-arama-arayuzu` · **Ön koşul:** Faz 09 tamam

## Hedef
Arama motorunu şık bir arayüzle birleştirip uçtan uca çalışan MVP'yi (Gün 14) çıkarmak (FR-04, FR-06, FR-07).

## TODO

**Ana ekran — Ara (mockup: fig4)**
- [x] Büyük doğal dil arama çubuğu (`st.form`, Enter ile gönder, odakta açılış) + örnek sorgu çipleri
- [x] Sol kenar filtreleri: içerik türü (çoklu), tarih aralığı, etiketler, arama modu (Anlamsal/Hızlı); etkin filtre özeti + 'Filtreleri temizle'
- [x] Sonuç kartları: tür rozeti, başlık, tarih, `similarity_pill` (%), eşleşen metin özeti (vurgulu, kaçışlı), küçük resim, etiket çipleri
- [x] Sayfalama (10'ar) ve sonuç sayısı + süre bilgisi ('7 sonuç · 0,21 sn')

**Detay görünümü**
- [x] Karta tıklayınca `st.dialog` veya yan panel: büyütülebilir görsel, tam OCR metni, not, link (güvenli `rel=noopener`), etiketler, tarih
- [x] Düzenle/Sil düğmeleri bu fazda eklenmez (Faz 11'de gelir); detay yalnızca okuma görünümüdür

**Arşiv ekranı (mockup: fig6, iskelet)**
- [x] Etiketlere göre gruplanmış liste, tür/tarih filtreleri, kayıt seçince detay

**Entegrasyon ve MVP**
- [ ] Gerçek OCR + embedding + hibrit arama ile uçtan uca senaryo: 'Geçen ay arkadaşımın önerdiği uygun fiyatlı kafe' → doğru kayıt üst sıralarda *(Faz 06–09 bekleniyor; LocalSearchEngine + FakeOCREngine ile doğrulandı)*
- [x] `tests/integration/test_e2e_search.py` (AppTest veya servis düzeyi)
- [ ] MVP etiketi: `git tag v0.1.0-mvp` (Gün 14 hedefi), GitHub Release taslağı *(Faz 06–09 ile birleşim sonrası `main` üzerinde etiketlenecek)*

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Kart ve detayda tüm kullanıcı/OCR/link metinleri escape; link yalnızca http/https ve `noopener noreferrer`; filtre değerleri izin listesinden.
- **Performans ve Hız:** Arama çağrısı yalnızca form gönderiminde çalışır (her tuşta değil); sonuç sayfalı render; küçük resim kullanımı; `st.cache_data` yalnızca veri sürüm sayacı anahtarıyla.
- **Kullanıcı Deneyimi:** Boş durum ('Eşleşen kayıt bulunamadı…'), yükleniyor, hata; ilk kullanıcı için örnek sorgular; klavye ile gezinme; filtre değişince sonuç anında güncellenir.
- **Front-End Tasarım Kalitesi:** Kartlar eşit ritim ve hizada; tek birincil eylem; focus-visible halkası; mockup fig4/fig6'ya sadık; 1280 + 390 px ekran görüntüleri `docs/screens/faz-10-*.png`; uzun metin `line-clamp`.

## Bitti sayılır (DoD)
- [x] Uçtan uca MVP çalışıyor *(LocalSearchEngine ile; gerçek model Faz 08–09'da bağlanır)*
- [x] Üç filtre birlikte çalışıyor
- [x] Kartlar/detay mockup'a uygun
- [x] Ekran görüntüleri incelendi
- [ ] `v0.1.0-mvp` etiketlendi
- [x] Testler yeşil

## Git
- Dal: `faz/10-arama-arayuzu` · Issue/Milestone: "Faz 10 — Arama Arayüzü, Sonuç Kartları, Filtreler ve Detay"
- Örnek commit'ler: `feat(ui): arama çubuğu ve filtreler`, `feat(ui): sonuç kartları ve detay`, `feat(ui): arşiv ekranı`, `test(e2e): kafe senaryosu`
- Bitişte: PR `[Faz 10] Arama Arayüzü, Sonuç Kartları, Filtreler ve Detay` → CI yeşil → squash merge → `git tag faz-10-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
