# ADR 0001 — Katmanlı Mimari ve Teknoloji Seçimi

- **Durum:** Kabul edildi
- **Tarih:** 2026-12-22
- **Sorumlu:** Beyza Betül Demir & Melike Sude Tekin

## Bağlam
Dijital Hafıza Dedektifi; kullanıcının seçtiği ekran görüntüsü, kısa not ve web bağlantılarını %100 yerel ortamda indeksleyip günlük konuşma diliyle aratan 3 haftalık bir prototiptir. Hem hızlı geliştirme hem de kesin gizlilik (sıfır bulut çağrısı, yalnızca `127.0.0.1`) gerektirir.

## Karar
1. **Dört katmanlı yapı:** `app/ui` (Streamlit) → `app/services` (iş mantığı) → `app/db` (SQLite) + `app/core` (sözleşmeler, modeller, sabitler). Üst katman yalnızca alt katmanı çağırır; arayüz içinde doğrudan SQL veya yapay zeka modeli çağrısı yapılmaz.
2. **Protocol tabanlı servis sözleşmeleri:** `IOCREngine`, `IEmbedder`, `ISearchEngine` arayüzleri `app/core/contracts.py` içinde tanımlanır. Bu sayede arayüz ve veritabanı fazları gerçek OCR/embedding modelleri hazır olmadan da sahte (`Fake*`) uygulamalarla paralel geliştirilebilir.
3. **Neden Streamlit + SQLite3 + NumPy:**
   - **Streamlit 1.68.0:** Ayrı bir React/FastAPI sunucusu kurmadan tek Python sürecinde yerel arayüz sağlar; `@st.cache_resource` ile modeller bellekte tek sefer tutulur.
   - **SQLite3 (WAL + FTS5):** Ekstra veritabanı veya vektör veritabanı sunucusu gerektirmez, tek dosya (`data/memory.db`) üzerinde hem ilişkisel veri hem tam metin araması (FTS5) hem de 384 boyutlu `float32` BLOB vektörlerini saklar.
   - **NumPy:** Prototip ölçeğinde (≤ 500–5.000 kayıt) normalize edilmiş matris çarpımı milisaniye düzeyinde kosinüs benzerliği hesaplar.

## Sonuçlar
- Kurulum tek `pip install` ve tek `streamlit run` komutuna iner.
- Harici vektör DB veya REST API katmanı kapsam dışı bırakılarak 21 günlük takvim korunur.
