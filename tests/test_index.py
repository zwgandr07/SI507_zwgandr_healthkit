"""Behavioral tests for the time index, including the falsification condition."""
import math
import random
from datetime import date, datetime, timedelta

import pytest

from healthkit.models import DailyRecord, HealthDataset, TimeIndex


def record(day, value, subject="p01"):
    return DailyRecord(subject, day, "steps", value, "count", "test fixture")


def test_falsification_index_matches_scan():
    """Deterministic independent scan oracle over unsorted, gapped observations."""
    rng = random.Random(507)
    origin = date(2020, 1, 1)
    rows = [record(origin + timedelta(days=i), rng.uniform(0, 20000))
            for i in range(200) if i % 5 != 0]
    rng.shuffle(rows)
    index = TimeIndex(rows)
    for _ in range(300):
        a, b = sorted([rng.randrange(-20, 230), rng.randrange(-20, 230)])
        start, end = origin + timedelta(days=a), origin + timedelta(days=b)
        expected = [r for r in rows if start <= r.day <= end]
        actual = index.query(start, end)
        assert actual.count == len(expected)
        assert actual.total == pytest.approx(math.fsum(r.value for r in expected), abs=1e-6)
        assert actual.mean == (pytest.approx(math.fsum(r.value for r in expected) / len(expected), abs=1e-6)
                               if expected else None)
        assert index.between(start, end) == tuple(sorted(expected, key=lambda r: r.day))


def test_inclusive_boundary_catches_bisect_left_end_bug():
    index = TimeIndex([record(date(2020, 1, 1), 4), record(date(2020, 1, 3), 9)])
    assert index.query(date(2020, 1, 3), date(2020, 1, 3)).total == 9
    assert index.query(date(2020, 1, 1), date(2020, 1, 3)).count == 2


def test_missing_day_is_not_a_recorded_zero():
    index = TimeIndex([record(date(2020, 1, 1), 0), record(date(2020, 1, 3), 12)])
    stats = index.query(date(2020, 1, 1), date(2020, 1, 3))
    assert stats.mean == 6
    assert stats.coverage == pytest.approx(2 / 3)
    missing = index.query(date(2020, 1, 2), date(2020, 1, 2))
    assert missing.mean is None and missing.count == 0 and missing.total == 0


def test_empty_index_and_reversed_range():
    index = TimeIndex([])
    assert index.query(date(2020, 1, 1), date(2020, 1, 2)).mean is None
    with pytest.raises(ValueError):
        index.query(date(2020, 1, 2), date(2020, 1, 1))


def test_duplicate_daily_keys_are_rejected():
    with pytest.raises(ValueError, match="Duplicate"):
        TimeIndex([record(date(2020, 1, 1), 4), record(date(2020, 1, 1), 5)])


def test_participants_are_never_mixed():
    day = date(2020, 1, 1)
    dataset = HealthDataset([record(day, 2, "a"), record(day, 100, "b")])
    assert dataset.indexes[("a", "steps")].query(day, day).mean == 2
    with pytest.raises(ValueError):
        TimeIndex(dataset.records)


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf")])
def test_record_rejects_invalid_values(value):
    with pytest.raises(ValueError):
        record(date(2020, 1, 1), value)


def test_record_rejects_wrong_unit_and_datetime():
    with pytest.raises(ValueError):
        DailyRecord("a", date(2020, 1, 1), "steps", 2, "kg", "fixture")
    with pytest.raises(ValueError):
        record(datetime(2020, 1, 1), 2)
