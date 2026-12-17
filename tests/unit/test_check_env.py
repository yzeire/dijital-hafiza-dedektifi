"""scripts/check_env.py icin birim testleri."""

from scripts import check_env


def test_check_python_version_passes_on_312_plus() -> None:
    """Python 3.12+ ortaminda surum kontrolu basarili donmelidir."""
    ok, message = check_env.check_python_version()
    assert ok is True
    assert "Python" in message


def test_check_sqlite_fts5_enabled() -> None:
    """SQLite FTS5 destegi etkin olmalidir."""
    ok, message = check_env.check_sqlite_fts5()
    assert ok is True
    assert "FTS5" in message
