"""SSRF korumali web baglantisi baslik ve kisa ozet cekme servisi."""

from __future__ import annotations

import html
import ipaddress
import logging
import re
import socket
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from app.core.config import (
    LINK_FETCH_TIMEOUT_SECONDS,
    LINK_MAX_BODY_BYTES,
    LINK_MAX_REDIRECTS,
    LINK_USER_AGENT,
)
from app.core.exceptions import ValidationError

logger = logging.getLogger(__name__)

MAX_SUMMARY_TITLE_LEN: int = 120
MAX_SUMMARY_DESC_LEN: int = 300

ALLOWED_SCHEMES: frozenset[str] = frozenset({"http", "https"})
BLOCKED_HOSTNAMES: frozenset[str] = frozenset(
    {"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"}
)
REDIRECT_STATUS_CODES: frozenset[int] = frozenset({301, 302, 303, 307, 308})

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]+")

ERR_LINK_BLOCKED = "Bu bağlantıya güvenlik nedeniyle erişilemiyor. Başlığı elle girebilirsin."
ERR_LINK_TOO_MANY_REDIRECTS = "Bağlantı çok fazla yönlendirme içeriyor. Başlığı elle girebilirsin."
ERR_LINK_TIMEOUT = "Bağlantı zaman aşımına uğradı. Başlığı elle girebilirsin."
ERR_LINK_TOO_LARGE = "Sayfa boyutu 1 MB sınırını aşıyor. Başlığı elle girebilirsin."
ERR_LINK_OFFLINE = (
    "Bağlantı özeti çekilemedi (çevrimdışı veya erişilemiyor). Başlığı elle girebilirsin."
)
ERR_LINK_NOT_HTML = "Bu bağlantı HTML sayfası değil. Başlığı elle girebilirsin."


@dataclass(frozen=True)
class LinkSummary:
    """Web baglantisindan cekilen baslik ve kisa ozet sonucu."""

    title: str
    description: str
    final_url: str
    ok: bool
    error: str | None = None


def _is_ip_blocked(ip_str: str) -> bool:
    """IP adresinin yerel, ozel veya link-local agda olup olmadigini kontrol eder."""
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True

    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped

    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
        or not ip.is_global
    )


def _is_hostname_blocked(hostname: str) -> bool:
    """Yerel veya dahili alan adlarini reddeder."""
    lowered = hostname.strip().rstrip(".").lower()
    if not lowered:
        return True
    if lowered in BLOCKED_HOSTNAMES:
        return True
    return lowered.endswith((".localhost", ".local", ".internal"))


def validate_and_resolve_url(
    url: str,
    *,
    resolver: Callable[..., list[Any]] = socket.getaddrinfo,
) -> tuple[str, list[str]]:
    """URL semasini, alan adini ve cozumlenen tum IP adreslerini SSRF acisindan dogrular."""
    clean_url = url.strip()
    if not clean_url:
        raise ValidationError(ERR_LINK_BLOCKED, detail="empty_url")

    parsed = urlparse(clean_url)
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise ValidationError(ERR_LINK_BLOCKED, detail=f"disallowed_scheme:{scheme}")

    if parsed.username or parsed.password:
        raise ValidationError(ERR_LINK_BLOCKED, detail="userinfo_not_allowed")

    hostname = parsed.hostname
    if not hostname or _is_hostname_blocked(hostname):
        raise ValidationError(ERR_LINK_BLOCKED, detail="blocked_hostname")

    try:
        port = parsed.port or (443 if scheme == "https" else 80)
    except ValueError as exc:
        raise ValidationError(ERR_LINK_BLOCKED, detail="invalid_port") from exc

    # IP literali ise DNS oncesi dogrudan kontrol et
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        if _is_ip_blocked(hostname):
            raise ValidationError(ERR_LINK_BLOCKED, detail="blocked_ip_literal")

    try:
        addr_infos = resolver(hostname, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValidationError(ERR_LINK_OFFLINE, detail=f"dns_failed:{type(exc).__name__}") from exc

    resolved_ips: list[str] = []
    for info in addr_infos:
        sockaddr = info[4]
        if not sockaddr:
            continue
        ip_str = str(sockaddr[0])
        if _is_ip_blocked(ip_str):
            raise ValidationError(ERR_LINK_BLOCKED, detail="blocked_resolved_ip")
        if ip_str not in resolved_ips:
            resolved_ips.append(ip_str)

    if not resolved_ips:
        raise ValidationError(ERR_LINK_OFFLINE, detail="no_resolved_ips")

    return clean_url, resolved_ips


def _sanitize_plain_text(raw: str | None, max_len: int) -> str:
    """Kontrol karakterlerini temizler, HTML kacisi uygular ve uzunlugu sinirlar."""
    if not raw:
        return ""
    cleaned = _CONTROL_CHARS_RE.sub(" ", raw)
    collapsed = " ".join(cleaned.split()).strip()
    if not collapsed:
        return ""
    escaped = html.escape(collapsed, quote=True)
    if len(escaped) <= max_len:
        return escaped
    return escaped[: max(0, max_len - 1)].rstrip() + "…"


def extract_html_summary(html_bytes: bytes, encoding: str | None = None) -> tuple[str, str]:
    """HTML iceriginden og:title / title ve meta description ozetini cikarir."""
    soup = BeautifulSoup(html_bytes, "html.parser", from_encoding=encoding)

    raw_title = ""
    og_title = soup.find("meta", attrs={"property": "og:title"})
    if og_title and og_title.get("content"):
        raw_title = str(og_title.get("content"))
    elif soup.title and soup.title.string:
        raw_title = str(soup.title.string)

    raw_desc = ""
    meta_desc = soup.find("meta", attrs={"name": re.compile(r"^description$", re.IGNORECASE)})
    if meta_desc and meta_desc.get("content"):
        raw_desc = str(meta_desc.get("content"))
    else:
        og_desc = soup.find("meta", attrs={"property": "og:description"})
        if og_desc and og_desc.get("content"):
            raw_desc = str(og_desc.get("content"))

    title = _sanitize_plain_text(raw_title, MAX_SUMMARY_TITLE_LEN)
    description = _sanitize_plain_text(raw_desc, MAX_SUMMARY_DESC_LEN)
    return title, description


def _default_http_get(
    url: str,
    *,
    timeout: float,
    headers: dict[str, str],
) -> requests.Response:
    return requests.get(
        url,
        timeout=timeout,
        headers=headers,
        cookies={},
        allow_redirects=False,
        stream=True,
    )


def fetch_summary(
    url: str,
    *,
    timeout: float = LINK_FETCH_TIMEOUT_SECONDS,
    max_redirects: int = LINK_MAX_REDIRECTS,
    max_body_bytes: int = LINK_MAX_BODY_BYTES,
    http_get: Callable[..., Any] | None = None,
    resolver: Callable[..., list[Any]] = socket.getaddrinfo,
) -> LinkSummary:
    """SSRF korumalariyla URL'den baslik ve kisa ozet ceker; hatada kaydi engellemez."""
    start = time.perf_counter()
    getter = http_get or _default_http_get
    headers = {
        "User-Agent": LINK_USER_AGENT,
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.1",
    }

    current_url = url.strip()
    redirects_followed = 0

    while True:
        try:
            current_url, _ = validate_and_resolve_url(current_url, resolver=resolver)
        except ValidationError as exc:
            logger.info("Link ozeti reddedildi: reason=%s", exc.detail)
            return LinkSummary(
                title="",
                description="",
                final_url=current_url,
                ok=False,
                error=exc.user_message,
            )

        elapsed = time.perf_counter() - start
        remaining = timeout - elapsed
        if remaining <= 0:
            logger.info("Link ozeti zaman asimina ugradi.")
            return LinkSummary(
                title="",
                description="",
                final_url=current_url,
                ok=False,
                error=ERR_LINK_TIMEOUT,
            )

        try:
            resp = getter(current_url, timeout=remaining, headers=headers)
        except requests.Timeout:
            logger.info("Link ozeti istek zaman asimi.")
            return LinkSummary(
                title="",
                description="",
                final_url=current_url,
                ok=False,
                error=ERR_LINK_TIMEOUT,
            )
        except (requests.RequestException, OSError) as exc:
            logger.info("Link ozeti baglanti hatasi: %s", type(exc).__name__)
            return LinkSummary(
                title="",
                description="",
                final_url=current_url,
                ok=False,
                error=ERR_LINK_OFFLINE,
            )

        try:
            status_code = int(getattr(resp, "status_code", 0))
            resp_headers = getattr(resp, "headers", {}) or {}

            if status_code in REDIRECT_STATUS_CODES:
                location = resp_headers.get("Location") or resp_headers.get("location")
                if not location:
                    return LinkSummary(
                        title="",
                        description="",
                        final_url=current_url,
                        ok=False,
                        error=ERR_LINK_OFFLINE,
                    )
                redirects_followed += 1
                if redirects_followed > max_redirects:
                    logger.info("Link ozeti yonlendirme sinirini asti.")
                    return LinkSummary(
                        title="",
                        description="",
                        final_url=current_url,
                        ok=False,
                        error=ERR_LINK_TOO_MANY_REDIRECTS,
                    )
                current_url = urljoin(current_url, str(location).strip())
                continue

            if not (200 <= status_code < 300):
                logger.info("Link ozeti HTTP hatasi: status=%d", status_code)
                return LinkSummary(
                    title="",
                    description="",
                    final_url=current_url,
                    ok=False,
                    error=ERR_LINK_OFFLINE,
                )

            content_type = str(
                resp_headers.get("Content-Type") or resp_headers.get("content-type") or ""
            ).lower()
            if content_type and not (
                "text/html" in content_type or "application/xhtml+xml" in content_type
            ):
                return LinkSummary(
                    title="",
                    description="",
                    final_url=current_url,
                    ok=False,
                    error=ERR_LINK_NOT_HTML,
                )

            content_length_raw = resp_headers.get("Content-Length") or resp_headers.get(
                "content-length"
            )
            if content_length_raw is not None:
                try:
                    if int(content_length_raw) > max_body_bytes:
                        logger.info("Link ozeti Content-Length sinirini asti.")
                        return LinkSummary(
                            title="",
                            description="",
                            final_url=current_url,
                            ok=False,
                            error=ERR_LINK_TOO_LARGE,
                        )
                except ValueError:
                    pass

            chunks: list[bytes] = []
            total_bytes = 0
            for chunk in resp.iter_content(chunk_size=16384):
                if not chunk:
                    continue
                total_bytes += len(chunk)
                if total_bytes > max_body_bytes:
                    logger.info("Link ozeti govde boyutu sinirini asti.")
                    return LinkSummary(
                        title="",
                        description="",
                        final_url=current_url,
                        ok=False,
                        error=ERR_LINK_TOO_LARGE,
                    )
                chunks.append(chunk)
                if (time.perf_counter() - start) > timeout:
                    logger.info("Link ozeti okuma sirasinda zaman asimina ugradi.")
                    return LinkSummary(
                        title="",
                        description="",
                        final_url=current_url,
                        ok=False,
                        error=ERR_LINK_TIMEOUT,
                    )

            body = b"".join(chunks)
            encoding = getattr(resp, "encoding", None)
        finally:
            close_fn = getattr(resp, "close", None)
            if callable(close_fn):
                close_fn()

        title, description = extract_html_summary(body, encoding=encoding)
        duration_ms = (time.perf_counter() - start) * 1000.0
        logger.info("Link ozeti cekildi: duration_ms=%.1f", duration_ms)
        return LinkSummary(
            title=title,
            description=description,
            final_url=current_url,
            ok=True,
            error=None,
        )
