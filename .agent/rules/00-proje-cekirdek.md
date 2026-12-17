<!-- Antigravity: Always On -->
> Proje çekirdeği: kapsam, mimari katmanlar, adlandırma

# Proje Çekirdeği
- Katmanlar: `app/ui` → `app/services` → `app/db` + `app/core`. Üst katman alt katmanı çağırır, tersi olmaz.
- Servisler arayüzlerle (Protocol/ABC) konuşur: `IOCREngine`, `IEmbedder`, `ISearchEngine`. Somut sınıflar `app/services/` içinde.
- Yapılandırma tek yerde: `app/core/config.py` (sabitler: eşikler, yollar, model adı). Sihirli sayı yok.
- Tablo/sütun adları rapordaki Tablo 6.1 ile birebir: `memory_items`, `ocr_extractions`, `item_embeddings`, `tags`, `item_tags`, `memory_fts`.
- Dil: kod ve tanımlayıcılar İngilizce, kullanıcıya görünen metin ve commit açıklamaları Türkçe.
- Türkçe metin normalizasyonu tek fonksiyonda (`normalize_tr`): İ/ı → i/ı dönüşümü, casefold, Unicode NFC. Arama ve indekslemede aynı fonksiyon.
- Kapsam dışı özellikler AGENTS.md §4'te; ekleme.
