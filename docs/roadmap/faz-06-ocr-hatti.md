# Faz 06 — OCR Hattı: Ön İşleme ve IOCREngine
**Gün:** Gün 3–8 · **Sorumlu:** Beyza · **Dal:** `faz/06-ocr-hatti` · **Ön koşul:** Faz 05 tamam

## Hedef
Türkçe/İngilizce ekran görüntülerinden metin okuyan, EasyOCR + Tesseract yedekli OCR motoru (FR-02'nin motor tarafı).

## TODO

**Ön işleme (`app/services/ocr/preprocess.py`)**
- [x] Pillow: RGB/alfa temizliği, gri tonlama, otomatik kontrast, en uzun kenar ≤ 1600 px'e küçültme, < 600 px ise büyütme
- [x] Karanlık tema tespiti (ortalama parlaklık < eşik) → görseli ters çevir; keskinleştirme (hafif)
- [x] Ön işleme saf fonksiyon ve her adım ayrı test edilebilir

**Motorlar (`app/services/ocr/`)**
- [x] `EasyOcrEngine(IOCREngine)`: `easyocr.Reader(['tr','en'], gpu=False)`, tembel yükleme, satırları okuma sırasına diz, güven skorunu 0–1 ortalaması
- [x] `TesseractEngine(IOCREngine)`: `pytesseract` `lang='tur+eng'`, `image_to_data` ile güven; `tesseract` bulunamazsa anlaşılır hata
- [x] `OcrService`: tercih edilen motor + otomatik yedek (birincil hata/çok düşük güvende ikinci motor); sonuç: metin, güven, motor, süre
- [x] Zaman aşımı (10 sn) ve boş sonuç durumu: `OcrResult(text='', confidence=0)` + uyarı bayrağı

**Ölçüm ve test**
- [x] `tests/fixtures/ocr/`: Pillow ile **sentetik** ekran görüntüleri üret (Türkçe cümleler: 'Kadıköy'de uygun fiyatlı kafe', açık/koyu tema, küçük punto) + beklenen metin
- [x] `scripts/ocr_eval.py`: karakter doğruluğu (CER'den 1-CER) ve süre; hedef ≥ %88, < 4 sn (`slow` işaretli testler)
- [x] Hata durumları: bozuk görsel, tamamen boş görsel, çok büyük görsel

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Görsel yalnızca bellekte işlenir/geçici dosya kullanılmaz; OCR çıktısı güvenilmez veri sayılır; Tesseract çağrısında shell kullanılmaz; loglara OCR metni yazılmaz.
- **Performans ve Hız:** Reader bir kez (`cache_resource` ile Faz 7'de bağlanacak tekil), ön işleme sonrası küçültme, ilk çağrı ısınma (warm-up) fonksiyonu; ortalama < 4 sn ölçülür ve `docs/PERF.md`'ye yazılır.
- **Kullanıcı Deneyimi:** Motor hata mesajları sade ('Yazılar okunamadı, metni elle girebilirsin'); düşük güven için uyarı verisi (`low_confidence=True`) hazırlanır.
- **Front-End Tasarım Kalitesi:** UI yok; güven rozeti için eşikler (<%60 sarı, <%40 kırmızı) `config.py`'de tanımlı.

## Bitti sayılır (DoD)
- [x] Her iki motor `IOCREngine` ile çalışır, yedek mantığı testli
- [x] Sentetik sette ortalama doğruluk ≥ %88 (veya kayda geçmiş sapma ve ön işleme iyileştirme planı)
- [x] Ortalama süre < 4 sn
- [x] `ocr_eval.py` çıktısı `docs/PERF.md`'de

## Git
- Dal: `faz/06-ocr-hatti` · Issue/Milestone: "Faz 06 — OCR Hattı: Ön İşleme ve IOCREngine"
- Örnek commit'ler: `feat(ocr): ön işleme hattı`, `feat(ocr): EasyOCR ve Tesseract motorları`, `test(ocr): sentetik doğruluk seti`
- Bitişte: PR `[Faz 06] OCR Hattı: Ön İşleme ve IOCREngine` → CI yeşil → squash merge → `git tag faz-06-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
