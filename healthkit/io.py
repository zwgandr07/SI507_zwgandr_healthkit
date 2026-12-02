"""CSV validation and bounded, streaming Apple Health XML/ZIP ingestion."""

import csv
import io
import math
import zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta

from defusedxml import ElementTree

from .models import DailyRecord, HealthDataset, METRICS

MAX_XML_BYTES = 512 * 1024 * 1024
MAX_UPLOAD_BYTES = 200 * 1024 * 1024


def load_csv(source, name="PMData sample"):
    """Load normalized CSV, rejecting malformed rows rather than hiding them."""
    if isinstance(source, bytes):
        source = io.StringIO(source.decode("utf-8-sig"))
    rows = csv.DictReader(source)
    required = {"subject", "date", "metric", "value", "unit", "source"}
    if not required.issubset(rows.fieldnames or []):
        raise ValueError("CSV needs subject,date,metric,value,unit,source columns")
    records = []
    for line, row in enumerate(rows, 2):
        try:
            records.append(DailyRecord(row["subject"], date.fromisoformat(row["date"]),
                                       row["metric"], float(row["value"]), row["unit"], row["source"]))
        except (ValueError, TypeError, KeyError) as exc:
            raise ValueError(f"Invalid CSV row {line}: {exc}") from exc
    if not records:
        raise ValueError("No usable observations found")
    return HealthDataset(records, name)


def merge_intervals(intervals):
    """Union overlapping/touching intervals, O(n log n); rejects reversed dates."""
    merged = []
    for start, end in sorted(intervals):
        if end < start:
            raise ValueError("Sleep interval ends before it starts")
        if end == start:
            continue
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def sleep_by_day(intervals):
    """Union sleep, then assign noon-to-noon bins to the date of their ending noon.
    Timestamps here are local wall times; DST transitions are a stated limitation.
    """
    totals = defaultdict(float)
    for start, end in merge_intervals(intervals):
        cursor = start
        while cursor < end:
            noon = cursor.replace(hour=12, minute=0, second=0, microsecond=0)
            boundary = noon if cursor < noon else noon + timedelta(days=1)
            stop = min(boundary, end)
            totals[boundary.date()] += (stop - cursor).total_seconds() / 3600
            cursor = stop
    return totals


def _local_time(value):
    # Preserve the sample's exported local calendar, without using the server TZ.
    return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)


def _split_additive(start, end, value):
    """Proportionally allocate interval totals across local midnights."""
    if end <= start:
        return [(start.date(), value)]
    duration = (end - start).total_seconds()
    result = []
    cursor = start
    while cursor < end:
        midnight = (cursor + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        stop = min(midnight, end)
        result.append((cursor.date(), value * (stop - cursor).total_seconds() / duration))
        cursor = stop
    return result


APPLE_TYPES = {
    "HKQuantityTypeIdentifierStepCount": ("steps", {"count": 1}, "sum"),
    "HKQuantityTypeIdentifierAppleExerciseTime": ("active_minutes", {"min": 1}, "sum"),
    "HKQuantityTypeIdentifierRestingHeartRate": ("resting_hr", {"count/min": 1, "bpm": 1}, "mean"),
    "HKQuantityTypeIdentifierHeartRate": ("heart_rate", {"count/min": 1, "bpm": 1}, "mean"),
    "HKQuantityTypeIdentifierBodyMass": ("weight", {"kg": 1, "lb": 0.45359237}, "last"),
}
ASLEEP = {"HKCategoryValueSleepAnalysisAsleep", "HKCategoryValueSleepAnalysisAsleepUnspecified",
          "HKCategoryValueSleepAnalysisAsleepCore", "HKCategoryValueSleepAnalysisAsleepDeep",
          "HKCategoryValueSleepAnalysisAsleepREM", "1", "3", "4", "5"}


def load_apple(data, filename="export.xml", preferred_source=None):
    """Parse XML or one export.xml ZIP member without extraction or disk storage.
    Exact duplicates are removed. One source per metric is selected globally:
    explicit preference if available, then watch-named sources, then most days,
    then lexical name. Sources are never summed together. Byte limits apply.
    """
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Upload exceeds 200 MB")
    if filename.lower().endswith(".zip"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                members = [x for x in archive.infolist()
                           if x.filename.replace("\\", "/").split("/")[-1].lower() == "export.xml"]
                if len(members) != 1:
                    raise ValueError("ZIP must contain exactly one export.xml")
                if members[0].file_size > MAX_XML_BYTES:
                    raise ValueError("Expanded XML exceeds 512 MB")
                with archive.open(members[0]) as stream:
                    return _parse_apple(stream, preferred_source)
        except zipfile.BadZipFile as exc:
            raise ValueError("Invalid ZIP file") from exc
    if len(data) > MAX_XML_BYTES:
        raise ValueError("XML exceeds 512 MB")
    return _parse_apple(io.BytesIO(data), preferred_source)


def _parse_apple(stream, preferred_source):
    buckets = defaultdict(lambda: [0.0, 0, None])
    sleeps = defaultdict(list)
    seen = set()
    skipped = duplicates = accepted = 0
    root = None
    try:
        for event, element in ElementTree.iterparse(stream, events=("start", "end")):
            if root is None:
                root = element
                if root.tag != "HealthData":
                    raise ValueError("Expected an Apple HealthData root")
            if event != "end":
                continue
            if element.tag == "Record":
                a = element.attrib
                rtype = a.get("type", "")
                is_sleep = rtype == "HKCategoryTypeIdentifierSleepAnalysis"
                if rtype not in APPLE_TYPES and not is_sleep:
                    element.clear()
                    root.clear()
                    continue
                try:
                    start, end = _local_time(a["startDate"]), _local_time(a["endDate"])
                    if end < start or (end - start).days > 7:
                        raise ValueError("Invalid duration")
                    source = a.get("sourceName", "Unknown device") or "Unknown device"
                    identity = (rtype, source, a["startDate"], a["endDate"], a.get("unit"), a.get("value"))
                    if identity in seen:
                        duplicates += 1
                        continue
                    seen.add(identity)
                    if is_sleep:
                        if a.get("value") in ASLEEP:
                            sleeps[source].append((start, end))
                            accepted += 1
                    else:
                        metric, units, method = APPLE_TYPES[rtype]
                        factor = units[a.get("unit", "")]
                        value = float(a["value"]) * factor
                        if not math.isfinite(value) or value < 0:
                            raise ValueError("Invalid value")
                        parts = _split_additive(start, end, value) if method == "sum" else [(start.date(), value)]
                        for day, part in parts:
                            cell = buckets[(metric, source, day)]
                            if method == "last":
                                if cell[2] is None or start >= cell[2]:
                                    cell[:] = [part, 1, start]
                            else:
                                cell[0] += part
                                cell[1] += 1
                        accepted += 1
                except (KeyError, ValueError, OverflowError, TypeError):
                    skipped += 1
                finally:
                    element.clear()
                    root.clear()
            elif element.tag in {"Workout", "ActivitySummary", "Me", "ExportDate", "ClinicalRecord"}:
                element.clear()
                root.clear()
    except Exception as exc:
        # DefusedXML security exceptions are also surfaced as a readable import error.
        if isinstance(exc, ValueError):
            raise
        raise ValueError("Unable to read Apple Health XML; check its format") from exc
    by_metric = defaultdict(lambda: defaultdict(dict))
    for (metric, source, day), (total, count, _) in buckets.items():
        method = next(v[2] for v in APPLE_TYPES.values() if v[0] == metric)
        by_metric[metric][source][day] = total / count if method == "mean" else total
    for source, intervals in sleeps.items():
        by_metric["sleep_hours"][source] = sleep_by_day(intervals)
    records, selected = [], []
    for metric, sources in by_metric.items():
        source = min(sources, key=lambda s: (s != preferred_source, "watch" not in s.lower(),
                                            -len(sources[s]), s))
        selected.append(f"{METRICS[metric][0]}: {source}")
        for day, value in sources[source].items():
            records.append(DailyRecord("My data", day, metric, value, METRICS[metric][1], source))
    if not records:
        raise ValueError("No supported observations found in this export")
    notes = [f"Accepted samples: {accepted:,}; exact duplicates removed: {duplicates:,}; invalid samples skipped: {skipped:,}.",
             "One source per metric; source overlap is not added together.",
             "Sleep uses local noon-to-noon bins. Local wall-clock durations do not adjust DST transitions."]
    return HealthDataset(records, "Apple Health upload", notes + selected)
