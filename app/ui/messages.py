"""Arayuz ve servis katmanlarinda kullanilan sade Turkce hata ve basari mesajlari."""

from __future__ import annotations

ERR_INVALID_IMAGE = "Bu dosya okunamadı. PNG, JPG veya WEBP (en çok 10 MB) yükleyebilirsin."
ERR_PATH_TRAVERSAL = "Geçersiz dosya yolu tespit edildi."
ERR_TITLE_REQUIRED = "Başlık alanı boş bırakılamaz."
ERR_TITLE_TOO_LONG = "Başlık en fazla 120 karakter olabilir."
ERR_TEXT_TOO_LONG = "Metin veya not en fazla 5000 karakter olabilir."
ERR_INVALID_DATE = "Tarih YYYY-AA-GG (ISO-8601) biçiminde olmalıdır."
ERR_INVALID_URL = "Geçerli bir web bağlantısı (http:// veya https://) girin."
ERR_TOO_MANY_TAGS = "Bir kayda en fazla 10 etiket eklenebilir."
ERR_ITEM_NOT_FOUND = "Kayıt bulunamadı veya daha önce silinmiş."

MSG_ITEM_SAVED = "Kayıt yerel hafızaya güvenle eklendi."
MSG_ITEM_UPDATED = "Kayıt ve arama indeksi güncellendi."
MSG_ITEM_DELETED = "Kayıt ve ilişkili dosyalar kalıcı olarak silindi."
