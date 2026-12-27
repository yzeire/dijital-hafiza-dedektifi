# Faz 12 — Performans ve Hız Optimizasyonu
**Gün:** Gün 17–18 · **Sorumlu:** Beyza & Melike · **Dal:** `faz/12-performans` · **Ön koşul:** Faz 11 tamam

## Hedef
Ölçüme dayalı iyileştirme: tüm bütçeleri sağlamak ve kanıtlamak.

## TODO

**Ölçüm**
- [x] `scripts/bench.py` genişlet: soğuk açılış, ilk arama (model yükü dahil), sıcak arama p50/p95, OCR ortalama, 500 ve 2000 kayıt ölçeği, bellek (RSS)
- [x] `cProfile`/`py-spy` ile en yavaş 5 fonksiyon; bulguları `docs/PERF.md`'ye yaz (önce/sonra tablosu)

**İyileştirme**
- [x] OCR: görsel küçültme eşiği ve ön işleme maliyeti ayarı; Reader ısınma (arka planda, ilk kullanımda bekletmeden)
- [x] Arama: aday küme dilimleme, matris `float32` bitişik (contiguous), `bm25` sorgusunun `LIMIT` ile sınırlanması
- [x] UI: gereksiz `rerun`ları azalt (`st.fragment`, `session_state`), küçük resim kullanımı, sayfalama; ağır importları tembel yap
- [x] SQLite: `ANALYZE`, sorgu planı doğrulaması, toplu yazımda tek transaction

**Kabul**
- [x] Hibrit < 500 ms · TF-IDF < 250 ms · OCR < 4 sn · vektör < 10 ms (500 kayıt) — sonuçlar PERF.md'de
- [x] Performans regresyon testi (`pytest -m perf`): bütçe aşılırsa kırmızı

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Optimizasyon güvenlik kontrollerini (doğrulama, sanitize, escape) atlamaz/zayıflatmaz; önbellek anahtarında kullanıcı metni sızdırılmaz.
- **Performans ve Hız:** Bu fazın tamamı: önce ölç → darboğaz → düzelt → tekrar ölç. Tahminle optimizasyon yapma; her iyileştirmenin etkisi sayıyla belgelenir.
- **Kullanıcı Deneyimi:** Beklemeler kullanıcıya görünür (ilerleme/spinner), tepki < 100 ms hissi: filtre/sayfa değişimi anlık; ilk arama modeli yüklerken açıklayıcı metin.
- **Front-End Tasarım Kalitesi:** Performans uğruna görsel kaliteden ödün yok: kart/küçük resim kalitesi korunur; layout kayması (jank) yok.

## Bitti sayılır (DoD)
- [x] Tüm bütçeler ölçülüp PERF.md'de belgeli
- [x] `pytest -m perf` yeşil
- [x] Soğuk açılış < 3 sn (modelsiz)
- [x] Bellek kullanımı makul (rapor: RSS)

## Git
- Dal: `faz/12-performans` · Issue/Milestone: "Faz 12 — Performans ve Hız Optimizasyonu"
- Örnek commit'ler: `perf(search): aday dilimleme`, `perf(ocr): ön işleme maliyeti`, `docs(perf): önce/sonra ölçümleri`
- Bitişte: PR `[Faz 12] Performans ve Hız Optimizasyonu` → CI yeşil → squash merge → `git tag faz-12-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
