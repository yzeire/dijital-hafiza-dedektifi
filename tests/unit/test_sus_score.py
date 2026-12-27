"""SUS ve pilot sure hesaplayicisi (scripts/sus_score.py) birim testleri."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.sus_score import (
    compute_sus_score,
    compute_time_reduction_pct,
    evaluate_pilot_csv,
    main,
)


def test_compute_sus_score_extremes_and_typical() -> None:
    """En yuksek (100), en dusuk (0) ve tipik SUS puanlarini dogrular."""
    assert compute_sus_score([5, 1, 5, 1, 5, 1, 5, 1, 5, 1]) == 100.0
    assert compute_sus_score([1, 5, 1, 5, 1, 5, 1, 5, 1, 5]) == 0.0
    assert compute_sus_score([4, 2, 5, 1, 4, 2, 5, 1, 4, 2]) == 85.0


def test_compute_sus_score_validation() -> None:
    """Eksik madde veya 1-5 disi degerlerde ValueError firlatilmalidir."""
    with pytest.raises(ValueError):
        compute_sus_score([5, 1, 5])
    with pytest.raises(ValueError):
        compute_sus_score([6, 1, 5, 1, 5, 1, 5, 1, 5, 1])


def test_compute_time_reduction_pct() -> None:
    """Klasik taramaya karsi yuzde sure azaltimi dogru hesaplanmalidir."""
    assert compute_time_reduction_pct(50.0, 20.0) == 60.0
    with pytest.raises(ValueError):
        compute_time_reduction_pct(0.0, 10.0)


def test_evaluate_pilot_csv_and_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CSV dosyasindan toplu SUS ortalamasi ve sure azalimi hesaplanabilmelidir."""
    csv_file = tmp_path / "pilot.csv"
    csv_file.write_text(
        "katilimci,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10,klasik_sn,uygulama_sn,notlar\n"
        "K01,5,1,5,1,5,1,5,1,5,1,50.0,15.0,Cok hizli\n"
        "K02,4,2,4,2,4,2,4,2,4,2,40.0,20.0,Anlasilir\n",
        encoding="utf-8",
    )
    summary = evaluate_pilot_csv(csv_file)
    assert summary.participant_count == 2
    assert summary.sus_mean == 87.5
    assert summary.sus_passed is True
    assert summary.time_reduction_pct == pytest.approx(61.11, abs=0.05)
    assert summary.time_reduction_passed is True

    rc = main(["--csv", str(csv_file)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "87.50" in out
