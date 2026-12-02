# HealthKit system specification

## 1. What the system claims to do

HealthKit is a small Streamlit application for exploring recorded wearable data.
Inputs are the included real PMData p01 sample, an Apple Health export.xml or
export.zip, or a normalized daily CSV. Outputs are observed-day averages and
coverage, dated trend charts, two-period comparisons, record tables, a descriptive
change ranking, and downloadable CSV/text files. The three primary interaction
modes are Overview, Compare periods, and Records & quality. All date filters are
inclusive. The indexed range query is used by overview cards and comparisons.

The app does not predict disease, give medical diagnoses, compute population
health percentiles, or call an AI API. Missing observations do not become zero.
No personal upload is written to disk, shared across sessions through a cache,
or sent to a third-party analysis service. The public sample alone is cached.
Uploading to a hosted instance still transfers the file to that server.

Target: A, aiming for Strong in Source and Structure, Contract and Spec,
Eval Quality, and User and Insight. This is a target, not a grade guarantee.

## 2. Data contracts

### PMData public sample

Source: Thambawita et al., *PMData: A Sports Logging Dataset*, MMSys 2020,
DOI https://doi.org/10.1145/3339825.3394926.
Publisher: https://datasets.simula.no/pmdata/ ; original files: https://osf.io/vx4bk/ .
The app includes only participant p01, not all 16 study participants.

The included ZIP retains five original JSON files obtained from p01/fitbit in
OSF Storage. `data/manifest.json` records their hashes, sizes, and row counts.
`python scripts/fetch_pmdata.py` reproduces the daily CSV offline. It processes
219,447 source samples and yields 606 daily records from 2019-11-01 to 2020-03-31.

| Input | Fields used | Transformation |
| --- | --- | --- |
| steps.json | dateTime, value | Sum distinct timestamp/value samples by exported local date. Zero-valued observed days are retained. |
| resting_heart_rate.json | dateTime, value.value | Keep the provided daily resting-heart-rate estimate, in bpm. Reject duplicate dates. |
| sleep.json | logId, dateOfSleep, minutesAsleep | Deduplicate logId; take the longest recorded sleep session on each date; divide minutes by 60. This is principal-session sleep, not total daily naps. |
| moderately_active_minutes.json; very_active_minutes.json | dateTime, value | Sum the two device-defined activity categories per date. |

No interpolation, demographic matching, medical labels, or missing-day imputation
is performed. The Fitbit active-minutes definition is not assumed equivalent to
Apple exercise minutes. The two sources are alternative inputs, not merged for
population inference. The sample is historical, small, and not representative.
Attribution and the older noncommercial terms are documented in data/SOURCE.md.

### Apple Health export

Source: a file explicitly uploaded by the current user, exported by Apple's
Health application. XML must have HealthData as its root. ZIP must contain
exactly one member whose basename is export.xml; members are streamed without
extracting their paths. Upload limit is 200 MiB; declared expanded XML limit is
512 MiB. XML entity expansion is rejected through defusedxml. These byte limits
do not guarantee a fixed memory ceiling or CPU budget on every possible file.

Supported Record fields: type, sourceName, startDate, endDate, value, unit.
Dates use each exported timestamp's local calendar/wall clock, independent of
the server timezone. Different timezones are not reconciled into a single home
timezone; elapsed durations crossing DST are not corrected. Intervals longer
than seven days, reversed times, negative/nonfinite values, unsupported units,
and malformed supported samples are skipped and counted. Unknown record types
are ignored. Malformed XML and exports without supported values raise errors.

| Record type suffix | Accepted units | Daily result |
| --- | --- | --- |
| StepCount | count | Sum; intervals across midnight allocated in proportion to wall-clock duration. |
| AppleExerciseTime | min | Same allocation rule, in minutes. |
| RestingHeartRate | count/min, bpm | Arithmetic mean of recorded values. |
| HeartRate | count/min, bpm | Arithmetic sample mean, not time-weighted or resting heart rate. |
| BodyMass | kg, lb | Convert lb using 0.45359237; keep latest timestamp per day (last input wins ties). |
| SleepAnalysis | recognized asleep category strings or 1/3/4/5 | Exclude awake/in-bed; union overlaps per source; split into noon-to-noon bins labeled by ending noon's date; output hours. |

Exact duplicates share (type, sourceName, startDate, endDate, unit, value).
For each metric choose ONE source across the entire import: explicit preferred
source if present, otherwise names containing 'watch' first, then greatest
number of observed days, then lexical source name. Never add phone and watch
totals. No fallback filling from a second source occurs on missing days. Partial
overlaps within one source may remain for additive quantities. The deduplication
set grows with input size; streaming XML does not imply constant total memory.

### Normalized CSV and domain objects

CSV columns: subject,date,metric,value,unit,source. Dates must be ISO YYYY-MM-DD.
Every DailyRecord has a nonempty subject/source, a date (not datetime), a finite
nonnegative value, and a canonical metric/unit pair defined in models.METRICS.
Blank/invalid rows and duplicate (subject, metric, date) keys raise ValueError.
Unsupported metrics are rejected. People and metrics are indexed separately.

### Analysis behavior

Range count is the number of observed dates; mean = sum/count, excluding missing
dates. Empty ranges return count=0, total=0, mean=None. Coverage=count/inclusive
calendar days and does not measure hours of wear. Reversed ranges raise ValueError.
Comparisons report B mean minus A mean; if either is empty, change is unavailable.
The table materializes every calendar date; missing cells remain NaN/blank.
The moving mean uses the displayed seven-calendar-day window, requiring three
observations. It is descriptive and starts at the selected range boundary.

For change ranking, compare each current value with the preceding 14 calendar
days (exclude current/future dates). At least seven earlier observations are
required. Score=abs(value-median)/max(1.4826*MAD,0.05*abs(median),0.5).
Sort by decreasing score then increasing date; display the ten largest. The
scale floor is a numerical rule, not a validated clinical threshold.

## 3. DS&A decision and evidence

Choice: a dictionary keyed by (participant,metric), each containing sorted
unique daily records, an ordered date tuple, and a prefix-sum tuple. Two binary
searches find inclusive endpoints. Count is the difference of endpoint positions;
sum is prefix[right]-prefix[left]. The alternative is an unsorted list scanned
for every query. Both must produce the same answer; the choice affects repeated
query cost, not a claim that scanning is incorrect.

Let n be observations in one series, k the returned observations, d requested
calendar days, m the displayed metrics, and q the number of repeated queries.

| Operation | Chosen index | List scan alternative |
| --- | --- | --- |
| Build | O(n log n) sorting, O(n) prefix storage | O(n) storage |
| Range count, sum, mean | O(log n) | O(n) |
| Range records in date order | O(log n+k) | O(n+k log k) including output sort |
| q range statistics queries | O(n log n+q log n) including build | O(qn) |
| Change ranking with window at most 14 daily records | O(k log n+k log k) | O(kn+k log k) |
| Wide calendar table | O(m log n+md) including materialization | O(mn+md) |

Sleep union is an auxiliary correctness step: sorting/merging s intervals takes
O(s log s), avoiding the double-counting caused by summing overlapping labels.
Apple duplicate detection takes expected O(r) time/space for r supported samples;
this is a material memory cost. PMData normalization is O(r), plus daily sorting.

Reproduce timing evidence: `python scripts/benchmark.py`; results are in
docs/benchmark.json. On the recorded machine, 300 queries on the real 152-day
step series took about 0.40 ms indexed and 2.39 ms by scanning (build 0.04 ms).
Both are already fast enough for this sample; the absolute benefit is small.
Explicitly synthetic scaling workloads of 1k/10k/100k daily records separately
show how query cost grows; they are not extra real participants. Index creation
can lose on one small, one-off query, while repeated windows favor the index.
Numbers are machine-dependent, not performance guarantees. The real study's
raw minute observations provide ingestion volume, not 100k independent days.

The correctness oracle is an independently written inclusive scan using fsum,
tested on unsorted data, gaps, boundary dates, empty windows, and 300 seeded
random intervals. A dedicated test catches accidentally excluding the end date.

## 4. Falsification line

If any inclusive date-range query returns a different observed-day count, sum,
or mean than an independent scan of the same validated records (absolute numeric
tolerance 1e-6), the indexed-query contract is broken.

Executable check: `python -m pytest tests/test_index.py::test_falsification_index_matches_scan -v`.
Other tests discriminate between correct behavior and summing heart rates,
zero-filling missing days, mixing users, adding device totals, counting duplicate
records, or double-counting overlapping sleep. Streamlit AppTest exercises all
three interaction modes. Limits: real uploaded Apple files have not been
validated against Apple's private device-priority aggregation implementation;
local-calendar/DST assumptions and same-source partial overlaps remain explicit.
