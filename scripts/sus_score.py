"""SUS (System Usability Scale) ve pilot sure karsilastirma hesaplayicisi (Faz 15)."""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

SUS_TARGET: float = 80.0
TIME_REDUCTION_TARGET_PCT: float = 40.0


@dataclass(frozen=True)
class PilotSummary:
    """SUS anketi ve klasik taramaya karsi sure azaltimi ozet sonuclari."""

    participant_count: int
    sus_scores: tuple[float, ...]
    sus_mean: float
    sus_median: float
    sus_min: float
    sus_max: float
    classic_avg_s: float | None = None
    app_avg_s: float | None = None
    time_reduction_pct: float | None = None

    @property
    def sus_passed(self) -> bool:
        """Ortalama SUS skorunun >= 80 hedefini saglayip saglamadigini dondurur."""
        return self.sus_mean >= SUS_TARGET

    @property
    def time_reduction_passed(self) -> bool:
        """Sure azaliminin >= %40 hedefini saglayip saglamadigini dondurur."""
        return (
            self.time_reduction_pct is not None
            and self.time_reduction_pct >= TIME_REDUCTION_TARGET_PCT
        )


def compute_sus_score(answers: list[int] | tuple[int, ...]) -> float:
    """10 maddelik (1-5) SUS yanitindan Brooke (1996) formulune gore 0-100 puani hesaplar."""
    if len(answers) != 10:
        raise ValueError(f"SUS anketi tam 10 madde icermelidir (gelen: {len(answers)}).")
    total = 0
    for idx, raw in enumerate(answers, start=1):
        val = int(raw)
        if val < 1 or val > 5:
            raise ValueError(f"Madde {idx} degeri 1..5 araliginda olmalidir (gelen: {val}).")
        total += (val - 1) if (idx % 2 == 1) else (5 - val)
    return round(total * 2.5, 2)


def compute_time_reduction_pct(classic_seconds: float, app_seconds: float) -> float:
    """Klasik galeri/klasor taramasina gore yuzde sure azalimini hesaplar."""
    if classic_seconds <= 0:
        raise ValueError("Klasik arama suresi pozitif olmalidir.")
    if app_seconds < 0:
        raise ValueError("Uygulama arama suresi negatif olamaz.")
    return round(((classic_seconds - app_seconds) / classic_seconds) * 100.0, 2)


def evaluate_pilot_csv(csv_path: Path) -> PilotSummary:
    """CSV dosyasindaki katilimci yanitlarindan SUS ve sure azalimi ozetini hesaplar.

    Beklenen sutunlar: `katilimci,q1..q10` ve istege bagli `klasik_sn,uygulama_sn`.
    """
    sus_scores: list[float] = []
    classic_times: list[float] = []
    app_times: list[float] = []

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if not row or not (row.get("q1") or "").strip():
                continue
            answers = [int(str(row[f"q{i}"]).strip()) for i in range(1, 11)]
            sus_scores.append(compute_sus_score(answers))
            c_raw = (row.get("klasik_sn") or "").strip()
            a_raw = (row.get("uygulama_sn") or "").strip()
            if c_raw and a_raw:
                classic_times.append(float(c_raw))
                app_times.append(float(a_raw))

    if not sus_scores:
        raise ValueError("CSV dosyasinda gecerli katilimci satiri bulunamadi.")

    classic_avg: float | None = None
    app_avg: float | None = None
    reduction_pct: float | None = None
    if classic_times and app_times:
        classic_avg = round(statistics.mean(classic_times), 2)
        app_avg = round(statistics.mean(app_times), 2)
        reduction_pct = compute_time_reduction_pct(classic_avg, app_avg)

    return PilotSummary(
        participant_count=len(sus_scores),
        sus_scores=tuple(sus_scores),
        sus_mean=round(statistics.mean(sus_scores), 2),
        sus_median=round(statistics.median(sus_scores), 2),
        sus_min=min(sus_scores),
        sus_max=max(sus_scores),
        classic_avg_s=classic_avg,
        app_avg_s=app_avg,
        time_reduction_pct=reduction_pct,
    )


def main(argv: list[str] | None = None) -> int:
    """Komut satiri giris noktasi."""
    parser = argparse.ArgumentParser(
        description="SUS (0-100) ve pilot gorev suresi azaltimi hesaplayicisi."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=None,
        help="Katilimci yanitlarini iceren CSV yolu (orn. docs/pilot/PILOT-SONUCLARI-SABLON.csv)",
    )
    parser.add_argument(
        "--answers",
        type=int,
        nargs=10,
        default=None,
        help="Tek katilimci icin 10 adet 1-5 SUS puani (orn. --answers 5 1 5 1 4 1 5 1 5 1)",
    )
    args = parser.parse_args(argv)

    if args.answers is not None:
        score = compute_sus_score(args.answers)
        status = "BASARILI (>= 80)" if score >= SUS_TARGET else "HEDEF ALTI (< 80)"
        print(f"Tekil SUS skoru: {score:.2f} / 100 [{status}]")
        return 0

    if args.csv is not None:
        summary = evaluate_pilot_csv(args.csv)
        print(f"Katilimci sayisi : {summary.participant_count}")
        print(
            f"SUS ort / medyan : {summary.sus_mean:.2f} / {summary.sus_median:.2f} "
            f"(min={summary.sus_min:.2f}, max={summary.sus_max:.2f}) "
            f"[hedef >= {SUS_TARGET:.0f}: {'OK' if summary.sus_passed else 'ALTINDA'}]"
        )
        if summary.time_reduction_pct is not None:
            print(
                f"Gorev suresi     : klasik={summary.classic_avg_s:.2f} sn · "
                f"uygulama={summary.app_avg_s:.2f} sn · "
                f"azalma=%{summary.time_reduction_pct:.1f} "
                f"[hedef >= %{TIME_REDUCTION_TARGET_PCT:.0f}: "
                f"{'OK' if summary.time_reduction_passed else 'ALTINDA'}]"
            )
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
