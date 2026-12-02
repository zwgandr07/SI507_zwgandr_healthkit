"""Domain records, validation, and an indexed collection of daily measurements."""

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from datetime import date
from math import isfinite

METRICS = {
    "steps": ("Steps", "count"),
    "sleep_hours": ("Sleep duration", "hours"),
    "resting_hr": ("Resting heart rate", "bpm"),
    "active_minutes": ("Active minutes", "min"),
    "weight": ("Weight", "kg"),
    "heart_rate": ("Heart rate (sample mean)", "bpm"),
}


@dataclass(frozen=True)
class DailyRecord:
    """One observed daily value. Date is a date (not datetime); value is finite
    and nonnegative; unit matches METRICS; subject and source are nonempty.
    A dataset contains at most one record per (subject, metric, day).
    """

    subject: str
    day: date
    metric: str
    value: float
    unit: str
    source: str

    def __post_init__(self):
        if type(self.day) is not date:
            raise ValueError("day must be a calendar date")
        if self.metric not in METRICS or self.unit != METRICS[self.metric][1]:
            raise ValueError("Unknown metric or incompatible unit")
        if not self.subject or not self.source or not isfinite(self.value) or self.value < 0:
            raise ValueError("Record identifiers and finite nonnegative value are required")


@dataclass(frozen=True)
class RangeStats:
    """Statistics for inclusive dates. Empty ranges have total=0 and mean=None.
    coverage measures observed days, not the amount of device wear time.
    """

    count: int
    total: float
    mean: float | None
    calendar_days: int

    @property
    def coverage(self):
        return self.count / self.calendar_days


class TimeIndex:
    """Immutable sorted daily series with prefix sums.

    Invariants: one subject/metric/unit, strictly increasing unique dates,
    prefix[0]=0, prefix[i+1]=prefix[i]+value[i]. Construction O(n log n),
    range statistics O(log n), extraction O(log n+k), storage O(n).
    Missing dates are absent, never zero-filled.
    """

    def __init__(self, records):
        self.records = tuple(sorted(records, key=lambda r: r.day))
        if len({(r.subject, r.metric, r.unit) for r in self.records}) > 1:
            raise ValueError("An index must contain one subject and metric")
        self.days = tuple(r.day for r in self.records)
        if len(set(self.days)) != len(self.days):
            raise ValueError("Duplicate daily observations")
        running = [0.0]
        for r in self.records:
            running.append(running[-1] + r.value)
        self.prefix = tuple(running)

    def _bounds(self, start, end):
        if start > end:
            raise ValueError("Start date must be on or before end date")
        return bisect_left(self.days, start), bisect_right(self.days, end)

    def query(self, start, end):
        """Return inclusive range statistics without scanning the selected values."""
        left, right = self._bounds(start, end)
        count = right - left
        total = self.prefix[right] - self.prefix[left]
        return RangeStats(count, total, total / count if count else None, (end - start).days + 1)

    def between(self, start, end):
        """Return observations in an inclusive interval."""
        left, right = self._bounds(start, end)
        return self.records[left:right]


class HealthDataset:
    """A collection of TimeIndex objects keyed by (subject, metric).
    Invariant: unique (subject, metric, date); no cross-person aggregation.
    """

    def __init__(self, records, name="Health records", notes=()):
        groups = {}
        for record in records:
            groups.setdefault((record.subject, record.metric), []).append(record)
        self.indexes = {key: TimeIndex(rows) for key, rows in groups.items()}
        self.name = name
        self.notes = tuple(notes)

    @property
    def subjects(self):
        return sorted({key[0] for key in self.indexes})

    @property
    def records(self):
        return tuple(r for key in sorted(self.indexes) for r in self.indexes[key].records)

    def metrics(self, subject):
        return [m for m in METRICS if (subject, m) in self.indexes]

    def span(self, subject):
        series = [v for (s, _), v in self.indexes.items() if s == subject and v.days]
        if not series:
            raise ValueError("No observations for this participant")
        return min(v.days[0] for v in series), max(v.days[-1] for v in series)
