# Faz 14 — UX ve Front-End Tasarım Cilası
**Gün:** Gün 19–20 · **Sorumlu:** Melike (Beyza destek) · **Dal:** `faz/14-ux-frontend-cila` · **Ön koşul:** Faz 13 tamam

## Hedef
Tüm ekranları tasarım çıtasına çıkarmak: tutarlılık, erişilebilirlik, duyarlılık, mikro-etkileşim ve metin cilası.

## TODO

**Görsel denetim**
- [ ] Her ekran için 1280×800 ve 390×844 ekran görüntüsü → rapordaki mockup'larla yan yana karşılaştırma (`docs/screens/faz-14-*.png`)
- [ ] Tutarlılık taraması: token dışı renk/ölçü (`grep` ile #hex ve px), tekrarlanan stil, bileşen yerine kopyalanmış HTML
- [ ] Hizalama, boşluk ritmi, tipografi ölçeği, uzun metin taşması, boş/yükleniyor/hata durumları tek tek

**Erişilebilirlik**
- [ ] Kontrast ≥ 4.5:1 (araçla ölç: örn. Playwright + axe veya manuel hesap), odak halkası, klavye ile tam akış (Tab sırası)
- [ ] Renk tek başına anlam taşımıyor (rozet ikon+metin), alanların etiketleri, `alt` metinleri, azaltılmış hareket (`prefers-reduced-motion`)

**Mikro-etkileşim ve metin**
- [ ] Hover/focus/disabled/loading durumları; kart hover yükselmesi (hafif), skeleton/spinner tutarlılığı
- [ ] Türkçe mikro-metin taraması (aynı kavram aynı kelime: 'kayıt', 'ekle', 'kalıcı sil'); noktalama, ton
- [ ] İlk kullanım rehberi: boş arşivde 3 adımlı karşılama (ekle → ara → bul) ve örnek veri yükleme seçeneği (sentetik)

**Duyarlılık**
- [ ] 390 px'te filtreler açılır panele dönüşür, kartlar tek sütun, düğmeler ≥ 44 px dokunma alanı, yatay kaydırma yok

**Kullanıcı testi hazırlığı**
- [ ] SUS formu ve görev listesi hazır (`docs/pilot/`): görev 1 'kafe önerisini bul', görev 2 'yeni ekran görüntüsü ekle', görev 3 'arşivi dışa aktar'

## Dört İlke — bu faza özgü kontrol
- **Güvenlik:** Cila sırasında eklenen HTML/CSS kullanıcı metnini kaçışsız basmaz; harici font/ikon/CDN eklenmez (gizlilik).
- **Performans ve Hız:** CSS tek dosya ve küçük; animasyonlar yalnızca `transform/opacity`; gereksiz yeniden render yok.
- **Kullanıcı Deneyimi:** Bu fazın yarısı: akışlar, durumlar, mikro-metin, ilk kullanım deneyimi, hata kurtarma; SUS ≥ 80 hedefi için yönlendirme.
- **Front-End Tasarım Kalitesi:** Bu fazın diğer yarısı: tasarım sistemi uyumu, hiyerarşi, ritim, kontrast, duyarlılık, 'varsayılan Streamlit' izlenimini ortadan kaldırma.

## Bitti sayılır (DoD)
- [ ] Tüm ekranlar mockup'larla karşılaştırıldı ve onaylandı
- [ ] Kontrast/klavye/duyarlılık kontrol listesi tamam
- [ ] Token dışı stil yok
- [ ] Pilot test materyalleri hazır
- [ ] Ekran görüntüleri `docs/screens/` içinde

## Git
- Dal: `faz/14-ux-frontend-cila` · Issue/Milestone: "Faz 14 — UX ve Front-End Tasarım Cilası"
- Örnek commit'ler: `style(ui): tutarlılık ve boşluk ritmi`, `feat(a11y): odak ve kontrast`, `feat(ui): ilk kullanım karşılaması`
- Bitişte: PR `[Faz 14] UX ve Front-End Tasarım Cilası` → CI yeşil → squash merge → `git tag faz-14-tamam` → `ROADMAP.md` durum tablosunu güncelle → DUR ve rapor ver.
