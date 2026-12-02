"""Rebuild the bundled daily CSV from genuine PMData p01 raw files (offline).

Accepts the included source ZIP, an OSF fitbit-folder ZIP, or the full official
archive. Only p01 is used; other participants are not silently merged.
"""

import argparse
import hashlib
import json
import sys
import zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from healthkit.analysis import dataset_csv
from healthkit.models import DailyRecord, HealthDataset, METRICS

FILES = ["steps.json", "sleep.json", "resting_heart_rate.json",
         "moderately_active_minutes.json", "very_active_minutes.json"]


def normalize_archive(archive_path):
    """Aggregate p01 without imputation. Use longest sleep session per date."""
    values = defaultdict(dict)
    manifest = []
    raw_count = 0
    with zipfile.ZipFile(archive_path) as archive:
        for filename in FILES:
            matches = [p for p in archive.namelist() if p == filename or
                       (p.endswith('/' + filename) and ('/p01/' in '/' + p or p.startswith('fitbit/')))]
            if len(matches) != 1:
                raise ValueError(f"Expected one p01 {filename}; found {len(matches)}")
            raw = archive.read(matches[0])
            rows = json.loads(raw)
            raw_count += len(rows)
            manifest.append({"file": filename, "sha256": hashlib.sha256(raw).hexdigest(),
                             "bytes": len(raw), "samples": len(rows)})
            if filename == "sleep.json":
                logs = set()
                for row in rows:
                    if row["logId"] in logs:
                        continue
                    logs.add(row["logId"])
                    day = date.fromisoformat(row["dateOfSleep"])
                    hours = float(row["minutesAsleep"]) / 60
                    values["sleep_hours"][day] = max(hours, values["sleep_hours"].get(day, 0))
            elif filename == "resting_heart_rate.json":
                for row in rows:
                    day = date.fromisoformat(row["dateTime"][:10])
                    if day in values["resting_hr"]:
                        raise ValueError("Duplicate PMData resting-heart-rate date")
                    values["resting_hr"][day] = float(row["value"]["value"])
            else:
                metric = "steps" if filename == "steps.json" else "active_minutes"
                seen = set()
                for row in rows:
                    identity = (row["dateTime"], str(row["value"]))
                    if identity in seen:
                        continue
                    seen.add(identity)
                    day = date.fromisoformat(row["dateTime"][:10])
                    values[metric][day] = values[metric].get(day, 0) + float(row["value"])
    records = [DailyRecord("p01", day, metric, value, METRICS[metric][1], "PMData / Fitbit Versa 2")
               for metric, days in values.items() for day, value in days.items()]
    dataset = HealthDataset(records)
    report = {"dataset": "PMData", "participant": "p01", "source": "https://osf.io/vx4bk/",
              "publication": "https://doi.org/10.1145/3339825.3394926",
              "raw_samples_processed": raw_count, "daily_records": len(records),
              "date_start": str(min(r.day for r in records)), "date_end": str(max(r.day for r in records)),
              "files": manifest, "csv_sha256": hashlib.sha256(dataset_csv(dataset).encode()).hexdigest()}
    return dataset, report


def convert(archive_path, destination):
    """Write the reproducible daily CSV and its provenance manifest."""
    dataset, report = normalize_archive(archive_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(dataset_csv(dataset), encoding="utf-8", newline="")
    destination.with_name("manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Source: PMData / participant p01")
    print(f"Raw samples processed: {report['raw_samples_processed']:,}")
    print(f"Daily records: {report['daily_records']:,}")
    print(f"Metrics: {', '.join(sorted(dataset.metrics('p01')))}")
    print(f"Date range: {report['date_start']} to {report['date_end']}")
    print(f"Wrote: {destination}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT / "data" / "pmdata_p01_source.zip")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "pmdata_daily.csv")
    args = parser.parse_args()
    convert(args.archive, args.output)
