# ADR 0002 — Hibrit Arama Skorlama Formülü (0.75 / 0.25)

- **Durum:** Kabul edildi
- **Tarih:** 2026-12-22
- **Sorumlu:** Beyza Betül Demir & Melike Sude Tekin

## Bağlam
Türkçe doğal dil sorgularında (ör. *"geçen ay arkadaşımın önerdiği uygun fiyatlı kafe"*) yalnızca yoğun vektör (embedding) benzerliği kullanıldığında, kısa sorgular veya özel isim/kod içeren aramalar (ör. `"PRJ-402"` veya `"Kadıköy"`) beklenen sırayı kaçırabilmektedir. Tersine, yalnızca anahtar kelime araması (FTS5) eş anlamlı veya kavramsal ifadeleri yakalayamaz.

## Karar
Arama motoru (`ISearchEngine`) iki sinyali `[0, 1]` aralığında normalize ederek birleştirir:

$$\text{skor} = 0.75 \times \text{anlamsal\_benzerlik} + 0.25 \times \text{sozcuksel\_skor}$$

- **Anlamsal benzerlik (0.75):** `paraphrase-multilingual-MiniLM-L12-v2` (384-D, L2-normalize `float32`) vektörlerinin kosinüs benzerliği.
- **Sözcüksel skor (0.25):** SQLite FTS5 BM25 skorunun `[0, 1]` aralığına normalize edilmiş hali.
- **Sabitler:** Ağırlıklar (`HYBRID_SEMANTIC_WEIGHT = 0.75`, `HYBRID_LEXICAL_WEIGHT = 0.25`) ve alt eşik (`HYBRID_SCORE_THRESHOLD = 0.15`) `app/core/config.py` içinde tutulur.
- **Yedek mod:** Embedding modeli hazır değilse veya kullanıcı seçerse sistem otomatik olarak TF-IDF + FTS5 yedek moduna düşer.

## Sonuçlar
- Kavramsal eşleşmeler ana sıralamayı belirlerken, tam kelime/özel isim eşleşmeleri skoru yukarı taşır.
- İleride değerlendirme setinde (Faz 15) ağırlıkların ayarlanması gerekirse yalnızca `config.py` değiştirilir.
