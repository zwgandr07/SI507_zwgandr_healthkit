"""Transparent summaries and comparisons; no clinical inference or AI service."""

import csv
import io
from datetime import timedelta
from statistics import median

from .models import METRICS


def dataset_csv(dataset):
    """Export the normalized daily contract as UTF-8 CSV text."""
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["subject", "date", "metric", "value", "unit", "source"])
    for r in dataset.records:
        writer.writerow([r.subject, r.day.isoformat(), r.metric, r.value, r.unit, r.source])
    return stream.getvalue()


def daily_table(dataset, subject, start, end):
    """A wide table with explicit missing dates; only the selected person is used."""
    import pandas as pd

    frame = pd.DataFrame(index=pd.date_range(start, end, name="date"))
    for metric in dataset.metrics(subject):
        records = dataset.indexes[(subject, metric)].between(start, end)
        values = pd.Series({pd.Timestamp(r.day): r.value for r in records}, dtype=float)
        frame[metric] = values.reindex(frame.index)
    return frame


def period_comparison(dataset, subject, first, second):
    """Compare observed-day means. Missing days never contribute a zero."""
    result = []
    for metric in dataset.metrics(subject):
        index = dataset.indexes[(subject, metric)]
        a, b = index.query(*first), index.query(*second)
        change = b.mean - a.mean if a.mean is not None and b.mean is not None else None
        result.append({"Metric": METRICS[metric][0], "Unit": METRICS[metric][1],
                       "Period A mean": a.mean, "Period B mean": b.mean,
                       "Change (B - A)": change,
                       "A observed days": a.count, "B observed days": b.count,
                       "A coverage": a.coverage, "B coverage": b.coverage})
    return result


def unusual_days(index, start, end, window=14):
    """Rank deviations from the PRECEDING 14 calendar days (>=7 observations).
    Score = absolute deviation / max(1.4826*MAD, 5% of |median|, 0.5).
    This is a descriptive change score, not a medical threshold.
    """
    result = []
    for record in index.between(start, end):
        previous = index.between(record.day - timedelta(days=window), record.day - timedelta(days=1))
        if len(previous) < 7:
            continue
        baseline = median(r.value for r in previous)
        mad = median(abs(r.value - baseline) for r in previous)
        scale = max(1.4826 * mad, abs(baseline) * 0.05, 0.5)
        result.append({"Date": record.day, "Value": record.value, "Prior median": baseline,
                       "Change score": abs(record.value - baseline) / scale,
                       "Baseline days": len(previous)})
    return sorted(result, key=lambda x: (-x["Change score"], x["Date"]))


def summary_lines(dataset, subject, start, end):
    """Deterministic, checkable observations for download and the overview."""
    lines = [f"{dataset.name} | {subject} | {start} to {end}",
             "Observed-day means; coverage is not a device wear-time measure."]
    for metric in dataset.metrics(subject):
        stats = dataset.indexes[(subject, metric)].query(start, end)
        mean = f"{stats.mean:.2f}" if stats.mean is not None else "no data"
        lines.append(f"{METRICS[metric][0]}: mean {mean} {METRICS[metric][1]}; "
                     f"{stats.count}/{stats.calendar_days} days ({stats.coverage:.0%} coverage)")
    return lines
