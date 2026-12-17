# Faz 11 — Düzenleme, Gizlilik Paneli, JSON Dışa Aktarma ve Kalıcı Silme
**Gün:** Gün 15–18 · **Sorumlu:** Beyza & Melike · **Dal:** `faz/11-gizlilik-duzenleme` · **Ön koşul:** Faz 10 tamam

## Hedef
Kullanıcıya verisinin sahipliğini veren işlevler: düzenle (vektör yenile), dışa aktar, kalıcı sil (FR-08, KVKK).

## TODO

**Düzenleme**
- [ ] Detayda 'Düzenle': başlık, not, OCR metni, etiketler, tarih; kaydedince `reindex_fts` + embedding yenileme (`text_hash` değiştiyse)
- [ ] Değişiklik yoksa 'Kaydet' pasif; kaydedilmemiş değişiklik uyarısı

**Dışa aktarma (`app/services/export.py`)**
- [ ] Tüm arşivi JSON'a aktar: `schema_version`, `exported_at`, kayıtlar + etiketler + OCR metni (vektörler hariç); **göreli yollar**, mutlak yol/kullanıcı adı yok
- [ ] İsteğe bağlı: görselleri içeren ZIP (`data/exports/`), UTF-8, doğrulama testi (geri okunabilir JSON)
- [ ] İndirme `st.download_button` ile; dosya adı `dijital-hafiza-YYYYMMDD.json`

**Silme**
- [ ] Tek kayıt silme: onay penceresi; DB + FTS + vektör + dosya + küçük resim
- [ ] Tüm veriyi silme: 'SİL' yazdırarak onay, etkilenen kayıt sayısı gösterimi, sonunda `VACUUM`, vektör indeksi sıfırlama
- [ ] Silinen kaydın arama sonuçlarında ve bellek matrisinde kalmadığını doğrulayan test

**Gizlilik paneli (mockup: fig6 sağ alt)**
- [ ] Durum özeti: 'Tüm veri bu cihazda', veri klasörü yolu, kayıt sayısı, disk kullanımı, model durumu, ağ kullanımı (yalnızca link özeti)
- [ ] 'Verilerim' bölümü: Dışa aktar · Kalıcı sil; KVKK metni (sade, 5 madde)

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Dışa aktarma yol/sistem bilgisi sızdırmaz; silme gerçekten kalıcı (dosya+DB+FTS+`VACUUM`); onaysız toplu silme yok; telemetri yok ibaresi doğrulanabilir (ağ çağrısı envanteri).
- **Performans ve Hız:** Silme/dışa aktarma büyük arşivde (1000 kayıt) bloklamadan çalışır (`st.status`); vektör indeksi sürüm sayacı ile tek seferde yenilenir.
- **Kullanıcı Deneyimi:** Yıkıcı eylemde onay + sonuç bildirimi; dışa aktarmada dosya adı ve içerik özeti; düzenlemede anlık doğrulama.
- **Front-End Tasarım Kalitesi:** Gizlilik paneli sakin ve güven veren görünüm (adaçayı vurgu); tehlikeli eylemler ayrı 'tehlike bölgesi' kartında, hata rengi ile; 1280/390 px ekran görüntüleri.

## Bitti sayılır (DoD)
- [ ] Düzenleme → arama sonucu güncel
- [ ] JSON dışa aktarma geçerli ve temiz
- [ ] Kalıcı silme testli (dosya+DB+FTS+matris)
- [ ] Gizlilik paneli çalışıyor
- [ ] Testler yeşil

## Git
- Dal: `faz/11-gizlilik-duzenleme` · Issue/Milestone: "Faz 11 — Düzenleme, Gizlilik Paneli, JSON Dışa Aktarma ve Kalıcı Silme"
- Örnek commit'ler: `feat(edit): kayıt düzenleme ve vektör yenileme`, `feat(export): JSON dışa aktarma`, `feat(privacy): kalıcı silme ve gizlilik paneli`
- Bitişte: PR `[Faz 11] Düzenleme, Gizlilik Paneli, JSON Dışa Aktarma ve Kalıcı Silme` → CI yeşil → squash merge → `git tag faz-11-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
