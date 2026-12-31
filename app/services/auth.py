"""Guvenli kullanici kayit, giris, oturum, profil ve gorunum tercihleri servisi."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import shutil
import sqlite3
import uuid
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

from app.core.config import DB_PATH, THUMBS_DIR, UPLOADS_DIR
from app.core.exceptions import ValidationError
from app.core.models import AuthSession, BackgroundType, ThemeMode, UserProfile
from app.db.connection import db_session
from app.db.fts import delete_fts
from app.db.migrate import run_migrations
from app.services.storage import ensure_private_dir, safe_path, validate_image

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
_SAFE_GRADIENT_RE = re.compile(
    r"^linear-gradient\(\s*\d{1,3}deg\s*,\s*#[0-9A-Fa-f]{6}\s+\d{1,3}%\s*,"
    r"\s*#[0-9A-Fa-f]{6}\s+\d{1,3}%(?:\s*,\s*#[0-9A-Fa-f]{6}\s+\d{1,3}%)?\s*\)$"
)

ALLOWED_THEME_MODES: frozenset[str] = frozenset({"dark", "light", "system"})
ALLOWED_BG_TYPES: frozenset[str] = frozenset({"default", "preset", "solid", "gradient", "custom"})
ALLOWED_PRESET_IDS: frozenset[str] = frozenset(
    {"noir-desk", "midnight-library", "warm-parchment", "emerald-study", "minimal-slate"}
)

SESSION_TTL_DAYS: int = 30
MIN_PASSWORD_LEN: int = 8
MAX_PASSWORD_LEN: int = 128
MAX_NAME_LEN: int = 80
_SCRYPT_N: int = 2**14
_SCRYPT_R: int = 8
_SCRYPT_P: int = 1


def _now_utc() -> datetime:
    return datetime.now(tz=UTC)


def _now_iso() -> str:
    return _now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")


def hash_password(password: str) -> str:
    """Parolayi rastgele 16 bayt salt + scrypt ile tek yonlu olarak ozetler."""
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=32,
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verilen parolanin saklanan scrypt ozetiyle sabit zamanda eslestigini dogrular."""
    parts = stored_hash.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return False
    try:
        n_val = int(parts[1])
        r_val = int(parts[2])
        p_val = int(parts[3])
        salt = bytes.fromhex(parts[4])
        expected = bytes.fromhex(parts[5])
    except ValueError:
        return False
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=n_val,
        r=r_val,
        p=p_val,
        dklen=len(expected),
    )
    return hmac.compare_digest(derived, expected)


def hash_session_token(raw_token: str) -> str:
    """Oturum belirtecini veritabaninda saklamak icin SHA-256 ile ozetler."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _validate_email(email: str) -> str:
    clean = email.strip().lower()
    if not clean or len(clean) > 254 or not _EMAIL_RE.match(clean):
        raise ValidationError("Lütfen geçerli bir e-posta adresi girin.")
    return clean


def _validate_full_name(full_name: str) -> str:
    clean = full_name.strip()
    if len(clean) < 2 or len(clean) > MAX_NAME_LEN:
        raise ValidationError(f"Ad soyad 2 ile {MAX_NAME_LEN} karakter arasında olmalıdır.")
    return clean


def _validate_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_LEN:
        raise ValidationError(f"Şifre en az {MIN_PASSWORD_LEN} karakter olmalıdır.")
    if len(password) > MAX_PASSWORD_LEN:
        raise ValidationError(f"Şifre en fazla {MAX_PASSWORD_LEN} karakter olabilir.")


def _validate_preferences(
    theme_mode: str,
    bg_type: str,
    bg_value: str,
) -> tuple[ThemeMode, BackgroundType, str]:
    if theme_mode not in ALLOWED_THEME_MODES:
        raise ValidationError("Geçersiz tema seçimi. Koyu, açık veya sistem seçilebilir.")
    if bg_type not in ALLOWED_BG_TYPES:
        raise ValidationError("Geçersiz arka plan türü.")

    clean_val = bg_value.strip()
    if bg_type == "default":
        clean_val = ""
    elif bg_type == "preset":
        if clean_val not in ALLOWED_PRESET_IDS:
            raise ValidationError("Geçersiz hazır arka plan seçimi.")
    elif bg_type == "solid":
        if not _HEX_COLOR_RE.match(clean_val):
            raise ValidationError("Düz arka plan rengi #RRGGBB biçiminde olmalıdır.")
    elif bg_type == "gradient":
        if not _SAFE_GRADIENT_RE.match(clean_val):
            raise ValidationError("Geçersiz gradient arka plan tanımı.")
    elif bg_type == "custom":
        if not re.fullmatch(r"bg_[0-9a-f]{32}\.jpg", clean_val):
            raise ValidationError("Özel arka plan görseli bulunamadı.")

    return theme_mode, bg_type, clean_val  # type: ignore[return-value]


def _row_to_user(row: sqlite3.Row) -> UserProfile:
    return UserProfile(
        id=int(row["id"]),
        full_name=str(row["full_name"]),
        email=str(row["email"]),
        theme_mode=str(row["theme_mode"]),  # type: ignore[arg-type]
        bg_type=str(row["bg_type"]),  # type: ignore[arg-type]
        bg_value=str(row["bg_value"]),
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
    )


class AuthService:
    """Kullanici kaydi, giris, oturum dogrulama, profil ve hesap silme islemleri."""

    def __init__(
        self,
        *,
        db_path: Path | str = DB_PATH,
        uploads_dir: Path = UPLOADS_DIR,
        thumbs_dir: Path = THUMBS_DIR,
    ) -> None:
        self._db_path = db_path
        self._uploads_dir = uploads_dir
        self._thumbs_dir = thumbs_dir
        run_migrations(db_path)

    def _create_session(
        self,
        conn: sqlite3.Connection,
        user: UserProfile,
        *,
        device_label: str = "web",
    ) -> AuthSession:
        raw_token = secrets.token_urlsafe(32)
        now = _now_utc()
        expires = now + timedelta(days=SESSION_TTL_DAYS)
        now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        expires_iso = expires.strftime("%Y-%m-%dT%H:%M:%SZ")
        conn.execute(
            """
            INSERT INTO auth_sessions (user_id, token_hash, device_label, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?);
            """,
            (user.id, hash_session_token(raw_token), device_label[:64], now_iso, expires_iso),
        )
        return AuthSession(token=raw_token, user=user, expires_at=expires_iso)

    def register(
        self,
        *,
        full_name: str,
        email: str,
        password: str,
        password_confirm: str | None = None,
        device_label: str = "web",
    ) -> AuthSession:
        """Yeni kullanici hesabi olusturur, parolayi scrypt ile hashler ve oturum acar."""
        clean_name = _validate_full_name(full_name)
        clean_email = _validate_email(email)
        _validate_password(password)
        if password_confirm is not None and password != password_confirm:
            raise ValidationError("Şifre ve şifre tekrarı birbiriyle eşleşmiyor.")

        pw_hash = hash_password(password)
        now = _now_iso()
        with db_session(self._db_path) as conn:
            existing = conn.execute(
                "SELECT id FROM users WHERE email = ?;",
                (clean_email,),
            ).fetchone()
            if existing is not None:
                raise ValidationError("Bu e-posta adresiyle kayıtlı bir hesap zaten var.")

            cur = conn.execute(
                """
                INSERT INTO users (
                    full_name, email, password_hash,
                    theme_mode, bg_type, bg_value, created_at, updated_at
                )
                VALUES (?, ?, ?, 'dark', 'default', '', ?, ?);
                """,
                (clean_name, clean_email, pw_hash, now, now),
            )
            user_id = int(cur.lastrowid)
            row = conn.execute("SELECT * FROM users WHERE id = ?;", (user_id,)).fetchone()
            user = _row_to_user(row)
            return self._create_session(conn, user, device_label=device_label)

    def login(
        self,
        *,
        email: str,
        password: str,
        device_label: str = "web",
    ) -> AuthSession:
        """E-posta ve parolayi dogrulayip yeni bir oturum belirteci uretir."""
        clean_email = _validate_email(email)
        if not password:
            raise ValidationError("E-posta veya şifre hatalı.")

        with db_session(self._db_path) as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?;",
                (clean_email,),
            ).fetchone()
            if row is None or not verify_password(password, str(row["password_hash"])):
                raise ValidationError("E-posta veya şifre hatalı.")
            user = _row_to_user(row)
            return self._create_session(conn, user, device_label=device_label)

    def verify_token(self, raw_token: str | None) -> UserProfile | None:
        """Bearer oturum belirtecini dogrular ve gecerliyse UserProfile dondurur."""
        if not raw_token or len(raw_token) < 16:
            return None
        token_hash = hash_session_token(raw_token.strip())
        now_iso = _now_iso()
        with db_session(self._db_path) as conn:
            row = conn.execute(
                """
                SELECT u.*
                FROM auth_sessions AS s
                JOIN users AS u ON u.id = s.user_id
                WHERE s.token_hash = ?
                  AND s.revoked_at IS NULL
                  AND s.expires_at > ?;
                """,
                (token_hash, now_iso),
            ).fetchone()
            if row is None:
                return None
            return _row_to_user(row)

    def logout(self, raw_token: str | None) -> None:
        """Verilen oturum belirtecini iptal eder."""
        if not raw_token:
            return
        now_iso = _now_iso()
        with db_session(self._db_path) as conn:
            conn.execute(
                "UPDATE auth_sessions SET revoked_at = ? WHERE token_hash = ?;",
                (now_iso, hash_session_token(raw_token.strip())),
            )

    def get_user(self, user_id: int) -> UserProfile | None:
        """Kullanici ID ile profili dondurur."""
        with db_session(self._db_path) as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?;", (int(user_id),)).fetchone()
            return _row_to_user(row) if row is not None else None

    def update_profile(self, user_id: int, *, full_name: str) -> UserProfile:
        """Kullanicinin gorunen adini gunceller."""
        clean_name = _validate_full_name(full_name)
        now = _now_iso()
        with db_session(self._db_path) as conn:
            cur = conn.execute(
                "UPDATE users SET full_name = ?, updated_at = ? WHERE id = ?;",
                (clean_name, now, int(user_id)),
            )
            if cur.rowcount == 0:
                raise ValidationError("Kullanıcı hesabı bulunamadı.")
            row = conn.execute("SELECT * FROM users WHERE id = ?;", (int(user_id),)).fetchone()
            return _row_to_user(row)

    def change_password(
        self,
        user_id: int,
        *,
        current_password: str,
        new_password: str,
        new_password_confirm: str | None = None,
    ) -> None:
        """Mevcut parolayi dogrular, yeni parolayi hashler ve eski oturumlari kapatir."""
        _validate_password(new_password)
        if new_password_confirm is not None and new_password != new_password_confirm:
            raise ValidationError("Yeni şifre ve şifre tekrarı eşleşmiyor.")

        now = _now_iso()
        with db_session(self._db_path) as conn:
            row = conn.execute(
                "SELECT password_hash FROM users WHERE id = ?;",
                (int(user_id),),
            ).fetchone()
            if row is None or not verify_password(current_password, str(row["password_hash"])):
                raise ValidationError("Mevcut şifreniz hatalı.")

            new_hash = hash_password(new_password)
            conn.execute(
                "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?;",
                (new_hash, now, int(user_id)),
            )
            conn.execute(
                "UPDATE auth_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL;",
                (now, int(user_id)),
            )

    def update_preferences(
        self,
        user_id: int,
        *,
        theme_mode: str,
        bg_type: str,
        bg_value: str = "",
    ) -> UserProfile:
        """Kullanicinin tema ve arka plan tercihlerini hesabina kaydeder."""
        safe_theme, safe_bg_type, safe_bg_val = _validate_preferences(theme_mode, bg_type, bg_value)
        now = _now_iso()
        with db_session(self._db_path) as conn:
            cur = conn.execute(
                """
                UPDATE users
                SET theme_mode = ?, bg_type = ?, bg_value = ?, updated_at = ?
                WHERE id = ?;
                """,
                (safe_theme, safe_bg_type, safe_bg_val, now, int(user_id)),
            )
            if cur.rowcount == 0:
                raise ValidationError("Kullanıcı hesabı bulunamadı.")
            row = conn.execute("SELECT * FROM users WHERE id = ?;", (int(user_id),)).fetchone()
            return _row_to_user(row)

    def save_custom_background(
        self,
        user_id: int,
        image_bytes: bytes,
        *,
        filename: str = "bg.jpg",
    ) -> UserProfile:
        """Kullanicinin yukledigi arka plan fotografini dogrular, EXIF temizler ve kaydeder."""
        validate_image(image_bytes, filename=filename)
        user_dir = ensure_private_dir(self._uploads_dir / f"u_{int(user_id)}")
        file_name = f"bg_{uuid.uuid4().hex}.jpg"
        target = safe_path(user_dir, file_name)

        with Image.open(BytesIO(image_bytes)) as img:
            oriented = ImageOps.exif_transpose(img).convert("RGB")
            oriented.thumbnail((1920, 1080))
            clean = Image.new("RGB", oriented.size)
            clean.paste(oriented)
            clean.save(target, format="JPEG", quality=84, optimize=True)

        # Eski ozel arka plan dosyasini temizle
        existing_user = self.get_user(user_id)
        if existing_user and existing_user.bg_type == "custom" and existing_user.bg_value:
            try:
                old_target = safe_path(user_dir, existing_user.bg_value)
                if old_target != target:
                    old_target.unlink(missing_ok=True)
            except ValidationError:
                pass

        return self.update_preferences(
            user_id,
            theme_mode=existing_user.theme_mode if existing_user else "dark",
            bg_type="custom",
            bg_value=file_name,
        )

    def resolve_custom_background_path(self, user: UserProfile) -> Path | None:
        """Kullanicinin ozel arka plan dosya yolunu guvenli sekilde cozer."""
        if user.bg_type != "custom" or not user.bg_value:
            return None
        user_dir = self._uploads_dir / f"u_{int(user.id)}"
        if not user_dir.exists():
            return None
        try:
            candidate = safe_path(user_dir, user.bg_value)
            return candidate if candidate.exists() else None
        except ValidationError:
            return None

    def delete_account(self, user_id: int, *, password: str) -> None:
        """Parolayi dogrulayip kullanici hesabini, tum kayitlarini ve dosyalarini kalici siler."""
        with db_session(self._db_path) as conn:
            row = conn.execute(
                "SELECT password_hash FROM users WHERE id = ?;",
                (int(user_id),),
            ).fetchone()
            if row is None or not verify_password(password, str(row["password_hash"])):
                raise ValidationError("Şifre doğrulanamadı; hesap silinmedi.")

            item_rows = conn.execute(
                "SELECT id FROM memory_items WHERE user_id = ?;",
                (int(user_id),),
            ).fetchall()
            for item_row in item_rows:
                delete_fts(conn, int(item_row["id"]))

            conn.execute("DELETE FROM users WHERE id = ?;", (int(user_id),))

        # Kullaniciya ozel dosya klasorlerini kalici temizle
        for base in (self._uploads_dir, self._thumbs_dir):
            user_dir = base / f"u_{int(user_id)}"
            if user_dir.exists() and user_dir.is_dir():
                shutil.rmtree(user_dir, ignore_errors=True)
