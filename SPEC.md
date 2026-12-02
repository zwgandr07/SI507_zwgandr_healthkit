# HealthKit specification

## 1. Scope

HealthKit reads the bundled PMData sample, Apple Health XML or ZIP, or a daily CSV. Users can inspect a trend, compare two periods, and export filtered daily records. The overview cards and period comparison both use the date index. Results describe the selected person's recorded measurements. The public sample is cached. Private uploads are processed in session memory.

## 2. Data contracts

**PMData.** Five Fitbit JSON files for p01 cover 2019-11-01 through 2020-03-31. The importer sums distinct step samples per day, keeps the provided resting heart rate, and adds moderate and very active minutes. For sleep, it deduplicates log IDs and keeps the longest session per date. The 219,447 source observations produce 606 daily records. The manifest records the hashes used to verify the offline rebuild. [Source and license](data/SOURCE.md)

**Apple Health.** XML requires a `HealthData` root. A ZIP must contain exactly one file named `export.xml`. Uploads are limited to 200 MiB and archived XML to 512 MiB expanded. The importer reads type, source, start and end times, unit, and value. It skips unknown types and counts invalid supported samples. Malformed XML or an export with no usable records raises an error.

| Metric | Daily aggregation |
| --- | --- |
| Steps, exercise minutes | Sum values. Split intervals crossing midnight in proportion to local duration. |
| Resting heart rate, heart rate | Average samples separately for each metric, in bpm. |
| Weight | Convert pounds to kilograms and keep the latest measurement. |
| Sleep | Merge overlapping asleep intervals. Assign hours to noon-to-noon windows by their ending date. |

Exact duplicate Apple samples count once. Each metric uses one source for the whole import. A supplied source name takes priority, followed by watch sources, then the most recorded days, then alphabetical order. Dates use local wall time. DST transitions and partial overlaps among additive records from the same device can affect totals.

**Daily CSV.** Required columns are `subject,date,metric,value,unit,source`. A `DailyRecord` needs a subject, a source, an ISO calendar date, a supported metric and unit, and a finite nonnegative value. Invalid records and duplicate subject/metric/date keys raise an error. Each participant and metric has its own series.

**Query results.** Both endpoints count. Coverage is recorded days divided by calendar days. A recorded zero contributes to the average. A missing day stays blank. An empty range has count and total zero and no mean. Reversed dates raise an error. Period change is B mean minus A mean and requires observations in both periods.

The trend's seven-calendar-day average needs three recorded days within the displayed range. Change ranking uses the preceding 14 calendar days and requires seven observations. The score is the absolute difference from the prior median divided by the largest of 1.4826 × MAD, 5% of the absolute median, and 0.5. MAD is the median absolute deviation. Ties are ordered by date.

## 3. Data structure and alternative

A dictionary maps each (subject, metric) pair to sorted daily records, dates, and prefix sums. Two binary searches locate the requested interval. Subtracting the two prefix sums gives its total. A direct scan is simpler for a single query, but it visits every observation again when the dates change.

| Operation on n observations | Time index | Direct scan |
| --- | --- | --- |
| Build | O(n log n) time, O(n) space | O(n) to store the list |
| Count, sum, mean for one interval | O(log n) | O(n) |
| Return k records in date order | O(log n + k) | O(n + k log k) for unsorted input |

On the 152-day step series, 300 queries took about 0.40 ms with the index and 2.39 ms with a scan. Building the index took about 0.04 ms. Both methods are fast at this size. Run `python scripts/benchmark.py` for the real sample and the separate synthetic scaling cases. [Recorded timings](docs/benchmark.json)

## 4. Falsification

The index fails its contract if its observed-day count differs from an independent inclusive scan, or if its sum or mean differs by more than 0.000001 on the same records.

```bash
python -m pytest tests/test_index.py::test_falsification_index_matches_scan -v
```

The test uses unsorted records, gaps, and 300 seeded date windows. A separate boundary test catches exclusion of the end date. Import tests cover duplicate samples, overlapping sleep intervals, and phone/watch overlap.
