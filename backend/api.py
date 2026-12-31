"""Dijital Hafiza Dedektifi — Web ve Android icin birlesik FastAPI REST API.

Tum mevcut Python OCR, MiniLM embedding, Hibrit/TF-IDF arama, SQLite FTS5,
EXIF temizligi ve SSRF korumasini koruyarak cok kullanicili izolasyonlu API sunar.
"""

import base64
import os
from io import BytesIO
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

from app.core.config import (
    DB_PATH,
    MAX_UPLOAD_BYTES,
    MODELS_CACHE_DIR,
    PROJECT_ROOT,
    THUMBS_DIR,
    UPLOADS_DIR,
)
from app.core.container import ServiceContainer, build_container
from app.core.exceptions import AppError, StorageError, ValidationError
from app.core.models import ItemType, MemoryItem, OcrResult, SearchFilters, SearchHit, UserProfile
from app.core.text import parse_tags
from app.services.auth import AuthService
from app.services.export import (
    default_export_filename,
    export_archive_json,
    export_archive_zip_bytes,
)
from app.services.link_fetcher import fetch_summary
from app.services.search import HybridSearchEngine

MOBILE_DIST_DIR: Path = PROJECT_ROOT / "mobile" / "dist"
ALLOWED_ITEM_TYPES: tuple[ItemType, ...] = ("screenshot", "note", "link", "drawing")


# ---------------------------------------------------------------------------
# Pydantic istek / yanit modelleri
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)
    password_confirm: str = Field(..., min_length=8, max_length=128)
    device_label: str = Field(default="web", max_length=64)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)
    device_label: str = Field(default="web", max_length=64)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=80)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)
    new_password_confirm: str = Field(..., min_length=8, max_length=128)


class DeleteAccountRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=128)


class PreferencesUpdateRequest(BaseModel):
    theme_mode: str = Field(default="dark")
    bg_type: str = Field(default="default")
    bg_value: str = Field(default="")


class NoteCreateRequest(BaseModel):
    title: str
    content_text: str
    user_note: str = ""
    record_date: str | None = None
    tags: list[str] = Field(default_factory=list)


class LinkCreateRequest(BaseModel):
    title: str
    source_url: str
    content_text: str = ""
    user_note: str = ""
    record_date: str | None = None
    tags: list[str] = Field(default_factory=list)


class LinkPreviewRequest(BaseModel):
    url: str


class DrawingCreateRequest(BaseModel):
    title: str
    image_data_url: str
    user_note: str = ""
    record_date: str | None = None
    tags: list[str] = Field(default_factory=list)


class ItemUpdateRequest(BaseModel):
    title: str
    content_text: str = ""
    user_note: str = ""
    record_date: str
    tags: list[str] = Field(default_factory=list)
    ocr_text: str | None = None


class SearchRequest(BaseModel):
    query: str
    types: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    date_from: str | None = None
    date_to: str | None = None
    mode: str = Field(default="auto")
    k: int = Field(default=50, ge=1, le=200)


# ---------------------------------------------------------------------------
# Serilestirme yardimcilari
# ---------------------------------------------------------------------------


def _serialize_user(user: UserProfile) -> dict[str, Any]:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "theme_mode": user.theme_mode,
        "bg_type": user.bg_type,
        "bg_value": user.bg_value,
        "has_custom_bg": user.bg_type == "custom" and bool(user.bg_value),
        "created_at": user.created_at,
        "updated_at": user.updated_at,
    }


def _serialize_ocr(ocr: OcrResult | None) -> dict[str, Any] | None:
    if ocr is None:
        return None
    return {
        "text": ocr.text,
        "confidence": ocr.confidence,
        "engine": ocr.engine,
        "lang": ocr.lang,
        "duration_ms": ocr.duration_ms,
        "low_confidence": ocr.low_confidence,
        "warning": ocr.warning,
    }


def _serialize_item(item: MemoryItem, ocr: OcrResult | None = None) -> dict[str, Any]:
    has_file = bool(item.file_path)
    return {
        "id": item.id,
        "item_type": item.item_type,
        "title": item.title,
        "content_text": item.content_text,
        "source_url": item.source_url,
        "user_note": item.user_note,
        "record_date": item.record_date,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
        "tags": list(item.tags),
        "has_image": has_file,
        "image_url": f"/api/media/{item.id}/image" if (has_file and item.id) else None,
        "thumb_url": f"/api/media/{item.id}/thumb" if (has_file and item.id) else None,
        "ocr": _serialize_ocr(ocr),
    }


def _serialize_hit(hit: SearchHit, ocr: OcrResult | None = None) -> dict[str, Any]:
    return {
        "item": _serialize_item(hit.item, ocr=ocr),
        "score": hit.score,
        "semantic": hit.semantic,
        "lexical": hit.lexical,
        "snippet": hit.snippet,
        "matched_in": hit.matched_in,
    }


def _decode_png_data_url(data_url: str) -> bytes:
    raw = data_url.strip()
    if "," in raw:
        header, b64_part = raw.split(",", 1)
        if not header.lower().startswith("data:image/png"):
            raise ValidationError("Çizim yalnızca PNG biçiminde kaydedilebilir.")
        raw = b64_part
    try:
        decoded = base64.b64decode(raw, validate=True)
    except Exception as exc:
        raise ValidationError("Geçersiz çizim verisi.") from exc
    if not decoded or len(decoded) > MAX_UPLOAD_BYTES:
        raise ValidationError("Çizim boyutu 10 MB sınırını aşamaz.")
    return decoded


def _extract_bearer(authorization: str | None, query_token: str | None = None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    if query_token:
        return query_token.strip()
    return None


# ---------------------------------------------------------------------------
# FastAPI uygulama fabrikasi
# ---------------------------------------------------------------------------


def _seed_vercel_demo(auth_svc: AuthService, container: ServiceContainer) -> None:
    """Vercel gecici ortaminda hizli deneme icin ornek demo hesabini olusturur."""
    demo_email = "demo@dijitalhafiza.com"
    demo_pass = os.getenv("DHD_DEMO_PASSWORD", "Dedektif2026!")
    try:
        session = auth_svc.register(
            full_name="Dedektif Demo",
            email=demo_email,
            password=demo_pass,
            password_confirm=demo_pass,
            device_label="vercel-seed",
        )
    except ValidationError:
        return

    uid = session.user.id
    container.items_service.add_note(
        title="Selin'in önerdiği Moda kafesi",
        content_text="Kadıköy Moda'da sakin, filtre kahvesi güzel ve prizli çalışma kafesi.",
        user_note="Hafta sonu ders çalışmak için harika bir yer.",
        tags=["kafe", "moda", "öneri"],
        user_id=uid,
    )
    container.items_service.add_note(
        title="Vize çalışma notu — Lineer Cebir",
        content_text="Özdeğer ve özvektör hesabı: det(A - lambda*I) = 0 karakteristiği.",
        user_note="Çarşamba 14:00 sınavı öncesi tekrar et.",
        tags=["ders", "sınav", "matematik"],
        user_id=uid,
    )
    container.items_service.add_link(
        title="SQLite FTS5 resmi dokümantasyonu",
        source_url="https://www.sqlite.org/fts5.html",
        content_text="Tam metin arama (FTS5) sanal tablo yapılandırması ve BM25 sıralama.",
        user_note="Hibrit arama motoru referans bağlantısı.",
        tags=["sqlite", "arama", "teknoloji"],
        user_id=uid,
    )


def create_app(
    *,
    db_path: Path | str = DB_PATH,
    uploads_dir: Path = UPLOADS_DIR,
    thumbs_dir: Path = THUMBS_DIR,
    models_cache_dir: Path = MODELS_CACHE_DIR,
    use_real_ocr: bool | None = None,
    use_real_embedder: bool | None = None,
    serve_frontend: bool = True,
) -> FastAPI:
    """Web ve Android mobil istemcisi icin guvenli FastAPI uygulamasini olusturur."""
    is_vercel = os.getenv("VERCEL") == "1"
    default_ml = "0" if is_vercel else "1"
    if use_real_ocr is None:
        use_real_ocr = os.getenv("DHD_USE_REAL_OCR", default_ml) == "1"
    if use_real_embedder is None:
        use_real_embedder = os.getenv("DHD_USE_REAL_EMBEDDING", default_ml) == "1"

    container: ServiceContainer = build_container(
        db_path=db_path,
        uploads_dir=uploads_dir,
        thumbs_dir=thumbs_dir,
        models_cache_dir=models_cache_dir,
        use_real_ocr=use_real_ocr,
        use_real_embedder=use_real_embedder,
    )
    auth_svc: AuthService = container.auth_service or AuthService(
        db_path=db_path,
        uploads_dir=uploads_dir,
        thumbs_dir=thumbs_dir,
    )
    if is_vercel:
        _seed_vercel_demo(auth_svc, container)

    app = FastAPI(
        title="Dijital Hafıza Dedektifi API",
        version="2.0.0",
        docs_url="/api/docs",
        redoc_url=None,
    )

    # Capacitor Android WebView (https://localhost, capacitor://localhost) ve yerel web izinleri
    allowed_origins_env = os.getenv("DHD_CORS_ORIGINS", "")
    allowed_origins = [
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://localhost",
        "https://localhost",
        "capacitor://localhost",
    ]
    if allowed_origins_env.strip():
        allowed_origins.extend(
            origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()
        )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_origin_regex=(
            r"^https?://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+"
            r"|192\.168\.\d+\.\d+)(:\d+)?$"
            r"|^https://[a-z0-9-]+\.vercel\.app$"
        ),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(ValidationError)
    async def _handle_validation(_req: Any, exc: ValidationError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": exc.user_message})

    @app.exception_handler(StorageError)
    async def _handle_storage(_req: Any, exc: StorageError) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": exc.user_message})

    @app.exception_handler(AppError)
    async def _handle_app_error(_req: Any, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": exc.user_message})

    def get_current_user(
        authorization: str | None = Header(default=None),
        token: str | None = Query(default=None),
    ) -> UserProfile:
        raw = _extract_bearer(authorization, token)
        user = auth_svc.verify_token(raw)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Oturum geçersiz veya süresi dolmuş. Lütfen tekrar giriş yapın.",
            )
        return user

    # ---------------- Saglik & Durum ----------------

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "version": "2.0.0",
            "mode": container.mode,
            "model_status": str(container.get_model_status().value),
            "ephemeral_storage": is_vercel,
        }

    # ---------------- Kimlik Dogrulama ----------------

    @app.post("/api/auth/register", status_code=201)
    def register(payload: RegisterRequest) -> dict[str, Any]:
        session = auth_svc.register(
            full_name=payload.full_name,
            email=payload.email,
            password=payload.password,
            password_confirm=payload.password_confirm,
            device_label=payload.device_label,
        )
        return {
            "token": session.token,
            "expires_at": session.expires_at,
            "user": _serialize_user(session.user),
        }

    @app.post("/api/auth/login")
    def login(payload: LoginRequest) -> dict[str, Any]:
        session = auth_svc.login(
            email=payload.email,
            password=payload.password,
            device_label=payload.device_label,
        )
        return {
            "token": session.token,
            "expires_at": session.expires_at,
            "user": _serialize_user(session.user),
        }

    @app.post("/api/auth/logout")
    def logout(authorization: str | None = Header(default=None)) -> dict[str, str]:
        auth_svc.logout(_extract_bearer(authorization))
        return {"message": "Oturum güvenli şekilde kapatıldı."}

    @app.post("/api/auth/forgot-password")
    def forgot_password(_payload: ForgotPasswordRequest) -> dict[str, Any]:
        # Durustluk: harici SMTP e-posta servisi olmadigindan sahte basari donulmez
        return {
            "supported": False,
            "message": (
                "Bu yerel gizlilik sürümünde harici e-posta (SMTP) servisi "
                "yapılandırılmamıştır; otomatik şifre sıfırlama bağlantısı gönderilemez. "
                "Hesabınıza erişemiyorsanız yöneticinizden yerel kurtarma talep edebilir "
                "veya yeni bir hesap oluşturabilirsiniz."
            ),
        }

    @app.get("/api/auth/me")
    def me(current_user: Annotated[UserProfile, Depends(get_current_user)]) -> dict[str, Any]:
        return {"user": _serialize_user(current_user)}

    @app.put("/api/auth/profile")
    def update_profile(
        payload: ProfileUpdateRequest,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        updated = auth_svc.update_profile(current_user.id, full_name=payload.full_name)
        return {"user": _serialize_user(updated)}

    @app.put("/api/auth/password")
    def change_password(
        payload: ChangePasswordRequest,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, str]:
        auth_svc.change_password(
            current_user.id,
            current_password=payload.current_password,
            new_password=payload.new_password,
            new_password_confirm=payload.new_password_confirm,
        )
        return {"message": "Şifreniz güncellendi. Lütfen yeni şifrenizle tekrar giriş yapın."}

    @app.delete("/api/auth/account")
    def delete_account(
        payload: DeleteAccountRequest,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, str]:
        auth_svc.delete_account(current_user.id, password=payload.password)
        if isinstance(container.search_engine, HybridSearchEngine):
            container.search_engine.invalidate()
        return {"message": "Hesabınız ve tüm kişisel verileriniz kalıcı olarak silindi."}

    # ---------------- Tema & Arka Plan Tercihleri ----------------

    @app.get("/api/preferences")
    def get_preferences(
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        return {
            "theme_mode": current_user.theme_mode,
            "bg_type": current_user.bg_type,
            "bg_value": current_user.bg_value,
            "has_custom_bg": current_user.bg_type == "custom" and bool(current_user.bg_value),
            "custom_bg_url": (
                "/api/media/background"
                if (current_user.bg_type == "custom" and current_user.bg_value)
                else None
            ),
        }

    @app.put("/api/preferences")
    def update_preferences(
        payload: PreferencesUpdateRequest,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        updated = auth_svc.update_preferences(
            current_user.id,
            theme_mode=payload.theme_mode,
            bg_type=payload.bg_type,
            bg_value=payload.bg_value,
        )
        return {"user": _serialize_user(updated)}

    @app.post("/api/preferences/background-image")
    async def upload_background_image(
        current_user: Annotated[UserProfile, Depends(get_current_user)],
        file: Annotated[UploadFile, File()],
    ) -> dict[str, Any]:
        data = await file.read()
        if len(data) > MAX_UPLOAD_BYTES:
            raise ValidationError("Arka plan görseli en fazla 10 MB olabilir.")
        updated = auth_svc.save_custom_background(
            current_user.id,
            data,
            filename=file.filename or "background.jpg",
        )
        return {
            "user": _serialize_user(updated),
            "custom_bg_url": "/api/media/background",
        }

    # ---------------- Istatistikler & Etiketler ----------------

    @app.get("/api/stats")
    def stats(current_user: Annotated[UserProfile, Depends(get_current_user)]) -> dict[str, Any]:
        counts = container.items_service.count_by_type(user_id=current_user.id)
        storage = container.items_service.get_storage_stats(user_id=current_user.id)
        return {
            "counts": counts,
            "total_items": sum(counts.values()),
            "storage": storage,
            "model_status": str(container.get_model_status().value),
        }

    @app.get("/api/tags")
    def list_tags(
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        tags = container.items_service.list_tag_counts(user_id=current_user.id)
        return {"tags": [{"name": name, "count": cnt} for name, cnt in tags]}

    # ---------------- OCR & Link Onizleme ----------------

    @app.post("/api/ocr/preview")
    async def ocr_preview(
        _current_user: Annotated[UserProfile, Depends(get_current_user)],
        file: Annotated[UploadFile, File()],
        engine: Annotated[str, Form()] = "easyocr",
    ) -> dict[str, Any]:
        data = await file.read()
        if not data or len(data) > MAX_UPLOAD_BYTES:
            raise ValidationError("Lütfen en fazla 10 MB boyutunda geçerli bir görsel seçin.")
        try:
            with Image.open(BytesIO(data)) as img:
                ocr_svc = container.get_ocr_service(engine)
                res = ocr_svc.extract(img)
        except (UnidentifiedImageError, OSError) as exc:
            raise ValidationError("Görsel okunamadı. PNG, JPG veya WEBP seçin.") from exc
        return {"ocr": _serialize_ocr(res)}

    @app.post("/api/link/preview")
    def link_preview(
        payload: LinkPreviewRequest,
        _current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        summary = fetch_summary(payload.url)
        return {
            "ok": summary.ok,
            "title": summary.title,
            "description": summary.description,
            "final_url": summary.final_url,
            "error": summary.error,
        }

    # ---------------- Kayitlar (CRUD — Kullanici Izolasyonlu) ----------------

    @app.get("/api/items")
    def list_items(
        current_user: Annotated[UserProfile, Depends(get_current_user)],
        item_type: Annotated[str | None, Query()] = None,
        tag: Annotated[str | None, Query()] = None,
        date_from: Annotated[str | None, Query()] = None,
        date_to: Annotated[str | None, Query()] = None,
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> dict[str, Any]:
        safe_types: tuple[ItemType, ...] = ()
        if item_type:
            requested = [t.strip() for t in item_type.split(",") if t.strip()]
            safe_types = tuple(t for t in requested if t in ALLOWED_ITEM_TYPES)  # type: ignore[misc]
        safe_tags = (tag.strip(),) if (tag and tag.strip()) else ()
        filters = SearchFilters(
            user_id=current_user.id,
            types=safe_types,
            tags=safe_tags,
            date_from=date_from,
            date_to=date_to,
        )
        items = container.items_service.list_items(filters=filters, limit=limit, offset=offset)
        total = container.items_service.count_items(filters=filters)
        ids = [it.id for it in items if it.id is not None]
        ocr_map = container.items_service.get_ocr_results_for_items(ids) if ids else {}
        return {
            "total": total,
            "items": [_serialize_item(it, ocr=ocr_map.get(it.id or -1)) for it in items],
        }

    @app.get("/api/items/{item_id}")
    def get_item(
        item_id: int,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        item = container.items_service.get_item(item_id, user_id=current_user.id)
        if item is None:
            raise HTTPException(status_code=404, detail="Kayıt bulunamadı.")
        ocr = container.items_service.get_ocr_result(item_id)
        return {"item": _serialize_item(item, ocr=ocr)}

    @app.post("/api/items/note", status_code=201)
    def create_note(
        payload: NoteCreateRequest,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        item = container.items_service.add_note(
            payload.title,
            payload.content_text,
            user_note=payload.user_note,
            record_date=payload.record_date,
            tags=payload.tags,
            user_id=current_user.id,
        )
        if isinstance(container.search_engine, HybridSearchEngine):
            container.search_engine.invalidate()
        return {"item": _serialize_item(item)}

    @app.post("/api/items/link", status_code=201)
    def create_link(
        payload: LinkCreateRequest,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        item = container.items_service.add_link(
            payload.title,
            payload.source_url,
            content_text=payload.content_text,
            user_note=payload.user_note,
            record_date=payload.record_date,
            tags=payload.tags,
            user_id=current_user.id,
        )
        if isinstance(container.search_engine, HybridSearchEngine):
            container.search_engine.invalidate()
        return {"item": _serialize_item(item)}

    @app.post("/api/items/screenshot", status_code=201)
    async def create_screenshot(
        current_user: Annotated[UserProfile, Depends(get_current_user)],
        file: Annotated[UploadFile, File()],
        title: Annotated[str, Form()],
        user_note: Annotated[str, Form()] = "",
        record_date: Annotated[str | None, Form()] = None,
        tags: Annotated[str, Form()] = "",
        ocr_text_override: Annotated[str | None, Form()] = None,
    ) -> dict[str, Any]:
        data = await file.read()
        item = container.items_service.add_screenshot(
            data,
            filename=file.filename or "screenshot.png",
            title=title,
            user_note=user_note,
            record_date=record_date or None,
            tags=parse_tags(tags),
            ocr_text_override=ocr_text_override,
            user_id=current_user.id,
        )
        if isinstance(container.search_engine, HybridSearchEngine):
            container.search_engine.invalidate()
        ocr = container.items_service.get_ocr_result(item.id) if item.id else None
        return {"item": _serialize_item(item, ocr=ocr)}

    @app.post("/api/items/drawing", status_code=201)
    def create_drawing(
        payload: DrawingCreateRequest,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        png_bytes = _decode_png_data_url(payload.image_data_url)
        item = container.items_service.add_drawing(
            png_bytes,
            title=payload.title,
            user_note=payload.user_note,
            record_date=payload.record_date,
            tags=payload.tags,
            user_id=current_user.id,
        )
        if isinstance(container.search_engine, HybridSearchEngine):
            container.search_engine.invalidate()
        return {"item": _serialize_item(item)}

    @app.put("/api/items/{item_id}")
    def update_item(
        item_id: int,
        payload: ItemUpdateRequest,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        item = container.items_service.update_item(
            item_id,
            title=payload.title,
            content_text=payload.content_text,
            user_note=payload.user_note,
            record_date=payload.record_date,
            tags=payload.tags,
            ocr_text=payload.ocr_text,
            user_id=current_user.id,
        )
        if isinstance(container.search_engine, HybridSearchEngine):
            container.search_engine.invalidate()
        ocr = container.items_service.get_ocr_result(item_id)
        return {"item": _serialize_item(item, ocr=ocr)}

    @app.delete("/api/items/{item_id}")
    def delete_item(
        item_id: int,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        deleted = container.items_service.delete_item(item_id, user_id=current_user.id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Kayıt bulunamadı.")
        if isinstance(container.search_engine, HybridSearchEngine):
            container.search_engine.invalidate()
        return {"deleted": True, "id": item_id}

    @app.delete("/api/items")
    def delete_all_items(
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        count = container.items_service.delete_all_items(user_id=current_user.id)
        if isinstance(container.search_engine, HybridSearchEngine):
            container.search_engine.invalidate()
        return {"deleted_count": count}

    # ---------------- Hibrit / TF-IDF Arama ----------------

    @app.post("/api/search")
    def search(
        payload: SearchRequest,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> dict[str, Any]:
        safe_types = tuple(t for t in payload.types if t in ALLOWED_ITEM_TYPES)
        filters = SearchFilters(
            user_id=current_user.id,
            types=safe_types,  # type: ignore[arg-type]
            tags=tuple(t.strip() for t in payload.tags if t.strip()),
            date_from=payload.date_from,
            date_to=payload.date_to,
        )
        engine = container.search_engine
        req_mode = "tfidf" if payload.mode == "tfidf" else "auto"
        if isinstance(engine, HybridSearchEngine):
            hits = engine.search(payload.query, filters=filters, k=payload.k, mode=req_mode)
            used_mode = engine.last_mode
        else:
            hits = engine.search(payload.query, filters=filters, k=payload.k)
            used_mode = "Hızlı yedek (TF-IDF)"

        hit_ids = [h.item.id for h in hits if h.item.id is not None]
        ocr_map = container.items_service.get_ocr_results_for_items(hit_ids) if hit_ids else {}
        return {
            "mode": used_mode,
            "total": len(hits),
            "hits": [_serialize_hit(h, ocr=ocr_map.get(h.item.id or -1)) for h in hits],
        }

    # ---------------- Disa Aktarma (Kullaniciya Ozel) ----------------

    @app.get("/api/export/json")
    def export_json(
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> Response:
        content = export_archive_json(db_path=db_path, user_id=current_user.id)
        return Response(
            content=content.encode("utf-8"),
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="{default_export_filename("json")}"'
            },
        )

    @app.get("/api/export/zip")
    def export_zip(
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> Response:
        content = export_archive_zip_bytes(
            db_path=db_path,
            uploads_dir=uploads_dir,
            user_id=current_user.id,
        )
        return Response(
            content=content,
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="{default_export_filename("zip")}"'
            },
        )

    # ---------------- Kimlik Dogrulamali Medya Dosyalari ----------------

    @app.get("/api/media/background")
    def get_custom_background(
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> FileResponse:
        bg_path = auth_svc.resolve_custom_background_path(current_user)
        if bg_path is None:
            raise HTTPException(status_code=404, detail="Özel arka plan bulunamadı.")
        return FileResponse(bg_path, media_type="image/jpeg")

    @app.get("/api/media/{item_id}/image")
    def get_item_image(
        item_id: int,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> FileResponse:
        item = container.items_service.get_item(item_id, user_id=current_user.id)
        if item is None:
            raise HTTPException(status_code=404, detail="Görsel bulunamadı.")
        path = container.items_service.resolve_image_path(item)
        if path is None:
            raise HTTPException(status_code=404, detail="Görsel dosyası bulunamadı.")
        return FileResponse(path)

    @app.get("/api/media/{item_id}/thumb")
    def get_item_thumb(
        item_id: int,
        current_user: Annotated[UserProfile, Depends(get_current_user)],
    ) -> FileResponse:
        item = container.items_service.get_item(item_id, user_id=current_user.id)
        if item is None:
            raise HTTPException(status_code=404, detail="Küçük resim bulunamadı.")
        path = container.items_service.resolve_thumb_path(item)
        if path is None:
            raise HTTPException(status_code=404, detail="Küçük resim dosyası bulunamadı.")
        return FileResponse(path)

    # ---------------- Birlesik Web Arayuzu (mobile/dist) ----------------

    if serve_frontend and MOBILE_DIST_DIR.exists():
        assets_dir = MOBILE_DIST_DIR / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str) -> FileResponse:
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="Uç nokta bulunamadı.")
            index_file = MOBILE_DIST_DIR / "index.html"
            if not index_file.exists():
                raise HTTPException(status_code=404, detail="Web arayüzü derlenmemiş.")
            return FileResponse(index_file)

    return app


app = create_app()
