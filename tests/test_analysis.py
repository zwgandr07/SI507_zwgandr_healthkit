"""Real-data reproducibility and user-facing comparison behavior."""
import hashlib
import io
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from healthkit.analysis import daily_table, dataset_csv, period_comparison, unusual_days
from healthkit.io import load_csv
from healthkit.models import DailyRecord, HealthDataset, TimeIndex

ROOT = Path(__file__).resolve().parents[1]


def sample():
    with (ROOT / "data/pmdata_daily.csv").open(encoding="utf-8") as stream:
        return load_csv(stream)


def test_real_data_checksum_and_expected_contract():
    manifest = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))
    assert hashlib.sha256((ROOT / "data/pmdata_daily.csv").read_bytes()).hexdigest() == manifest["csv_sha256"]
    data = sample()
    assert len(data.records) == 606
    assert data.subjects == ["p01"]
    assert data.span("p01") == (date(2019, 11, 1), date(2020, 3, 31))


def test_rebuild_from_raw_matches_bundled_csv():
    from scripts.fetch_pmdata import normalize_archive
    dataset, report = normalize_archive(ROOT / "data/pmdata_p01_source.zip")
    assert dataset_csv(dataset).encode() == (ROOT / "data/pmdata_daily.csv").read_bytes()
    assert report["raw_samples_processed"] == 219447


def test_csv_roundtrip_preserves_all_records():
    data = sample()
    assert load_csv(dataset_csv(data).encode()).records == data.records


def test_comparison_uses_observed_days_not_calendar_days():
    def r(day, value):
        return DailyRecord("a", date(2020, 1, day), "steps", value, "count", "fixture")
    data = HealthDataset([r(1, 0), r(3, 12), r(4, 9)])
    result = period_comparison(data, "a", (date(2020, 1, 1), date(2020, 1, 3)),
                               (date(2020, 1, 4), date(2020, 1, 5)))[0]
    assert result["Period A mean"] == 6
    assert result["Change (B - A)"] == 3
    assert result["A coverage"] == pytest.approx(2 / 3)
    table = daily_table(data, "a", date(2020, 1, 1), date(2020, 1, 5))
    assert table["steps"].isna().sum() == 2
    assert table["steps"].iloc[0] == 0


def test_empty_comparison_is_unavailable_not_zero():
    data = sample()
    result = period_comparison(data, "p01", (date(1800, 1, 1), date(1800, 1, 2)),
                               (date(2020, 1, 1), date(2020, 1, 2)))
    assert all(row["Period A mean"] is None and row["Change (B - A)"] is None for row in result)


def test_change_ranking_never_uses_current_or_future_values():
    start = date(2020, 1, 1)
    rows = [DailyRecord("a", start + timedelta(days=i), "steps", 100 if i < 8 else 1000,
                        "count", "fixture") for i in range(9)]
    index = TimeIndex(rows)
    result = unusual_days(index, start, start + timedelta(days=8))
    assert result[0]["Date"] == start + timedelta(days=8)
    assert result[0]["Prior median"] == 100
    assert result[0]["Baseline days"] == 8
