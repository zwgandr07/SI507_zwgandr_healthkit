"""Measure index build and repeated queries against scanning on identical inputs.

Sizes beyond the real daily series are explicitly synthetic scaling workloads,
not additional study participants. The small real dataset is measured separately.
"""
import argparse
import csv
import json
import random
import sys
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from healthkit.io import load_csv
from healthkit.models import DailyRecord, TimeIndex


def measure(rows, queries=300):
    start = time.perf_counter()
    index = TimeIndex(rows)
    build_ms = (time.perf_counter() - start) * 1000
    rng = random.Random(507)
    windows = []
    for _ in range(queries):
        a = rng.randrange(len(rows))
        b = min(len(rows) - 1, a + 29)
        windows.append((rows[a].day, rows[b].day))
    start = time.perf_counter()
    fast = [index.query(a, b) for a, b in windows]
    indexed_ms = (time.perf_counter() - start) * 1000
    start = time.perf_counter()
    slow = [sum(r.value for r in rows if a <= r.day <= b) for a, b in windows]
    scan_ms = (time.perf_counter() - start) * 1000
    if any(abs(x.total - y) > 1e-6 for x, y in zip(fast, slow)):
        raise AssertionError("Index disagrees with scan")
    return {"records": len(rows), "queries": queries, "build_ms": round(build_ms, 4),
            "indexed_ms": round(indexed_ms, 4), "scan_ms": round(scan_ms, 4),
            "query_speedup": round(scan_ms / indexed_ms, 2)}


if __name__ == "__main__":
    with (ROOT / "data/pmdata_daily.csv").open(encoding="utf-8") as stream:
        sample = load_csv(stream)
    real = list(sample.indexes[("p01", "steps")].records)
    results = [{"workload": "real PMData daily steps", **measure(real)}]
    for size in [1000, 10000, 100000]:
        rows = [DailyRecord("scaling-only", date(1800, 1, 1) + timedelta(days=i), "steps",
                            float((i * 7919) % 20000), "count", "synthetic benchmark") for i in range(size)]
        results.append({"workload": "synthetic scaling only", **measure(rows)})
    output = ROOT / "docs/benchmark.json"
    output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
