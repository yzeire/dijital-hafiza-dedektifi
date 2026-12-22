"""Uygulama genelinde kullanilan sade Turkce kullanici mesajli hata siniflari."""

from __future__ import annotations


class AppError(Exception):
    """Kullaniciya guvenli mesaj tasiyan temel uygulama hatasi."""

    default_message: str = "Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin."

    def __init__(self, user_message: str | None = None, detail: str = "") -> None:
        self.user_message: str = user_message or self.default_message
        self.detail: str = detail
        super().__init__(self.user_message)


class ValidationError(AppError):
    """Gecersiz kullanici girdisi veya dosya dogrulama hatasi."""

    default_message = "Girilen bilgi veya dosya geçersiz. Lütfen kontrol edip tekrar deneyin."


class OcrError(AppError):
    """OCR islemi sirasinda olusan hata."""

    default_message = "Görselden metin çıkarılamadı. Metni elle girebilirsiniz."


class ModelNotReadyError(AppError):
    """Yerel yapay zeka modeli hazir olmadiginda firlatilir."""

    default_message = (
        "Anlamsal arama modeli henüz hazır değil; sistem kelime tabanlı yedek modda çalışıyor."
    )


class StorageError(AppError):
    """Veritabani veya yerel dosya depolama hatasi."""

    default_message = "Kayıt yerel depolamaya yazılamadı veya okunamadı."
