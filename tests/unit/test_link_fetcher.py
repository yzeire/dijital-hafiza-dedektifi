"""SSRF korumali baglanti ozeti cekme servisi (app/services/link_fetcher.py) birim testleri."""

from __future__ import annotations

import socket
from typing import Any

import pytest
import requests

from app.services.link_fetcher import (
    ERR_LINK_BLOCKED,
    ERR_LINK_OFFLINE,
    ERR_LINK_TIMEOUT,
    ERR_LINK_TOO_LARGE,
    ERR_LINK_TOO_MANY_REDIRECTS,
    MAX_SUMMARY_DESC_LEN,
    MAX_SUMMARY_TITLE_LEN,
    extract_html_summary,
    fetch_summary,
)


class _FakeResponse:
    """Mock HTTP yaniti."""

    def __init__(
        self,
        *,
        status_code: int = 200,
        headers: dict[str, str] | None = None,
        chunks: list[bytes] | None = None,
        encoding: str | None = "utf-8",
    ) -> None:
        self.status_code = status_code
        self.headers = headers or {}
        self._chunks = chunks if chunks is not None else [b""]
        self.encoding = encoding
        self.closed = False

    def iter_content(self, chunk_size: int = 16384):  # noqa: ARG002
        yield from self._chunks

    def close(self) -> None:
        self.closed = True


def _public_resolver(host: str, port: int, type: int = 0) -> list[Any]:  # noqa: A002, ARG001
    """Public IP (93.184.216.34) donduren sahte DNS cozumleyici."""
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]


@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://127.0.0.1/secret",
        "http://127.0.0.1:8080/admin",
        "http://localhost/internal",
        "http://sub.localhost/test",
        "http://[::1]/secret",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/private",
        "http://172.16.0.1/private",
        "http://192.168.1.1/router",
        "file:///etc/passwd",
        "ftp://example.com/data.txt",
        "javascript:alert(1)",
        "http://user:pass@example.com/secret",
    ],
)
def test_ssrf_blocks_private_loopback_link_local_and_bad_schemes(blocked_url: str) -> None:
    """Ic ag IP'leri, link-local ve http/https disi semalar ag cagrisi yapmadan reddedilmelidir."""
    called = False

    def _never_called(*_args: Any, **_kwargs: Any) -> Any:
        nonlocal called
        called = True
        raise AssertionError("Ag cagrisi yapilmamaliydi")

    result = fetch_summary(blocked_url, http_get=_never_called)
    assert not result.ok
    assert not called
    assert result.title == ""
    assert result.description == ""
    assert result.error == ERR_LINK_BLOCKED


def test_ssrf_blocks_dns_resolving_to_private_or_ipv4_mapped_ip() -> None:
    """DNS sonucu ozel IP veya IPv4-mapped loopback donen alan adlari reddedilmelidir."""

    def _evil_resolver(host: str, port: int, type: int = 0) -> list[Any]:  # noqa: A002, ARG001
        return [(socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("::ffff:127.0.0.1", port, 0, 0))]

    result = fetch_summary("https://rebind.example.com/page", resolver=_evil_resolver)
    assert not result.ok
    assert result.error == ERR_LINK_BLOCKED


def test_ssrf_blocks_redirect_to_internal_network() -> None:
    """Acik bir URL ic aga yonlendirirse ikinci adimda SSRF korumasi devreye girmelidir."""
    requested_urls: list[str] = []

    def _fake_get(url: str, *, timeout: float, headers: dict[str, str]) -> _FakeResponse:  # noqa: ARG001
        requested_urls.append(url)
        return _FakeResponse(
            status_code=302,
            headers={"Location": "http://169.254.169.254/latest/meta-data/"},
        )

    result = fetch_summary(
        "https://public.example.com/go",
        http_get=_fake_get,
        resolver=_public_resolver,
    )
    assert not result.ok
    assert result.error == ERR_LINK_BLOCKED
    assert requested_urls == ["https://public.example.com/go"]


def test_redirect_limit_enforced_after_three_hops() -> None:
    """En fazla 3 yonlendirmeye izin verilmeli; 4. yonlendirmede reddedilmelidir."""

    def _loop_redirect(url: str, *, timeout: float, headers: dict[str, str]) -> _FakeResponse:  # noqa: ARG001
        return _FakeResponse(status_code=302, headers={"Location": "/next"})

    result = fetch_summary(
        "https://public.example.com/start",
        http_get=_loop_redirect,
        resolver=_public_resolver,
    )
    assert not result.ok
    assert result.error == ERR_LINK_TOO_MANY_REDIRECTS


def test_large_response_rejected_by_content_length_and_stream_limit() -> None:
    """1 MB uzeri Content-Length veya akis govdesi reddedilmelidir."""

    def _large_header(url: str, *, timeout: float, headers: dict[str, str]) -> _FakeResponse:  # noqa: ARG001
        return _FakeResponse(
            status_code=200,
            headers={"Content-Type": "text/html", "Content-Length": str(2 * 1024 * 1024)},
            chunks=[b"<html></html>"],
        )

    res_header = fetch_summary(
        "https://public.example.com/big",
        http_get=_large_header,
        resolver=_public_resolver,
    )
    assert not res_header.ok
    assert res_header.error == ERR_LINK_TOO_LARGE

    def _large_stream(url: str, *, timeout: float, headers: dict[str, str]) -> _FakeResponse:  # noqa: ARG001
        return _FakeResponse(
            status_code=200,
            headers={"Content-Type": "text/html"},
            chunks=[b"a" * 512, b"b" * 600],
        )

    res_stream = fetch_summary(
        "https://public.example.com/stream",
        max_body_bytes=1024,
        http_get=_large_stream,
        resolver=_public_resolver,
    )
    assert not res_stream.ok
    assert res_stream.error == ERR_LINK_TOO_LARGE


def test_timeout_and_offline_return_non_blocking_error() -> None:
    """Zaman asimi veya cevrimdisi hata istisna firlatmadan kullanici dostu hata donmelidir."""

    def _timeout_get(url: str, *, timeout: float, headers: dict[str, str]) -> _FakeResponse:  # noqa: ARG001
        raise requests.Timeout("timed out")

    res_to = fetch_summary(
        "https://public.example.com/slow",
        http_get=_timeout_get,
        resolver=_public_resolver,
    )
    assert not res_to.ok
    assert res_to.error == ERR_LINK_TIMEOUT

    def _offline_resolver(host: str, port: int, type: int = 0) -> list[Any]:  # noqa: A002, ARG001
        raise socket.gaierror("offline")

    res_off = fetch_summary("https://public.example.com/page", resolver=_offline_resolver)
    assert not res_off.ok
    assert res_off.error == ERR_LINK_OFFLINE


def test_fetch_summary_extracts_og_title_description_and_escapes_html() -> None:
    """Gecerli HTML sayfasindan baslik/ozet cikarilmali, escape edilmeli ve sinirlanmalidir."""
    long_desc = "Uzun aciklama " + ("x" * 400) + " <script>alert(1)</script>"
    html_doc = f"""
    <html>
      <head>
        <title>Fallback Baslik</title>
        <meta property="og:title" content='SQLite <b>FTS5</b> &amp; "Arama"'>
        <meta name="description" content="{long_desc}">
      </head>
      <body>Merhaba</body>
    </html>
    """.encode()

    def _ok_get(url: str, *, timeout: float, headers: dict[str, str]) -> _FakeResponse:  # noqa: ARG001
        assert "DijitalHafizaDedektifi" in headers["User-Agent"]
        return _FakeResponse(
            status_code=200,
            headers={"Content-Type": "text/html; charset=utf-8"},
            chunks=[html_doc],
        )

    result = fetch_summary(
        "https://public.example.com/docs",
        http_get=_ok_get,
        resolver=_public_resolver,
    )
    assert result.ok
    assert result.error is None
    assert "<b>" not in result.title
    assert "&lt;b&gt;" in result.title
    assert len(result.title) <= MAX_SUMMARY_TITLE_LEN
    assert len(result.description) <= MAX_SUMMARY_DESC_LEN
    assert "<script>" not in result.description


def test_extract_html_summary_falls_back_to_title_and_og_description() -> None:
    """og:title yoksa <title>, meta description yoksa og:description kullanilmalidir."""
    raw = b"""
    <html><head>
      <title>  Moda   Kafe   Rehberi  </title>
      <meta property="og:description" content="Sessiz calisma kafeleri ozeti.">
    </head></html>
    """
    title, desc = extract_html_summary(raw)
    assert title == "Moda Kafe Rehberi"
    assert desc == "Sessiz calisma kafeleri ozeti."
