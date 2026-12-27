# 3 Dakikalık Canlı Demo Senaryosu (`DEMO.md`)

Bu senaryo, jüri veya kullanıcı sunumunda **Dijital Hafıza Dedektifi v1.0.0** uygulamasının tüm temel yeteneklerini **%100 sentetik verilerle** 3 dakikada göstermek için hazırlanmıştır.

---

## Hazırlık (Sunumdan Önce — 30 sn)
1. Sanal ortamı etkinleştirip uygulamayı başlatın:
   ```bash
   streamlit run app/main.py
   ```
2. Tarayıcıda `http://127.0.0.1:8501` adresini açın.
3. Sol menüdeki **"Yalnızca Yerel · 127.0.0.1"** ve model durumu rozetlerinin göründüğünü doğrulayın.
4. *(İsteğe bağlı)* Daha önce kayıt yoksa ana ekrandaki **"Örnek Veri Yükle (Demo)"** düğmesine basarak 3 sentetik kayıt yükleyin veya `python scripts/seed_synthetic.py --count 25` ile örnek havuzu oluşturun.

---

## Canlı Akış (3 Dakika)

### 0:00 – 0:45 · Ekran Görüntüsü Ekleme ve Canlı OCR
1. Sol menüden **İçerik Ekle** sayfasına geçin.
2. **Ekran Görüntüsü (OCR)** sekmesinde `tests/fixtures/ocr/kafe_acik_tema.png` sentetik görselini yükleyin.
3. Görsel önizlemenin ve canlı OCR çıktısının (güven rozeti + süre ile) otomatik geldiğini gösterin.
4. OCR metninde ufak bir düzeltme yapın, başlık olarak *"Moda Kahve Atölyesi"*, etiket olarak `#kafe, #öneri` girin ve **Kaydet ve İndekse Ekle** düğmesine basın.

### 0:45 – 1:15 · Web Bağlantısı Özeti ve SSRF Güvenliği
1. **Web Bağlantısı** sekmesine geçin.
2. Güvenlik göstergesi olarak `http://127.0.0.1/admin` yazıp **Özeti Çek**'e basın → iç ağ adresinin engellendiğini ve sade Türkçe uyarı verildiğini gösterin.
3. Ardından `https://www.sqlite.org/fts5.html` bağlantısını not/özetle kaydedin.

### 1:15 – 2:15 · Günlük Konuşma Diliyle Hibrit Arama ve Filtreleme
1. **Ara** sayfasına dönün.
2. Arama kutusuna dosya adı veya tam kelime yerine günlük cümle yazın:
   > `Geçen ay arkadaşımın önerdiği uygun fiyatlı kafe`
3. Sonuç kartında eşleşen metnin vurgulandığını, benzerlik yüzdesinin ve arama süresinin (`< 0,5 sn`) göründüğünü vurgulayın.
4. Sol menüden **İçerik Türü**, **Tarih Aralığı** ve **Etiket** filtrelerini değiştirip sonuçların anlık daraldığını gösterin; **Arama Modu**'nu *"Hızlı (Kelime)"* (TF-IDF yedek) olarak değiştirip çevrimdışı yedeği gösterin.
5. Bir sonuç kartında **"Kaydı Aç →"** düğmesiyle detay modalını açın.

### 2:15 – 3:00 · Düzenleme, Gizlilik Paneli, Dışa Aktarma ve Kalıcı Silme
1. **Arşiv & Gizlilik** sayfasına geçin.
2. Bir kaydı seçip **Düzenle** ile başlık/etiket güncelleyin ve kaydedin (indeksin otomatik yenilendiğini belirtin).
3. Aşağıdaki **Yerel Gizlilik ve Veri Sahipliği** panelinde kayıt sayısı, disk kullanımı ve 5 maddelik **KVKK Aydınlatma Özeti**'ni gösterin.
4. **JSON Olarak Dışa Aktar** düğmesiyle taşınabilir yedeği indirin.
5. Tekil bir demo kaydında **Kaydı Sil → Evet, Kalıcı Sil** onay akışını gösterip sunumu tamamlayın.
