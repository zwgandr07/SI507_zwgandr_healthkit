# HealthKit

**SI 507 capstone · Tangxuan Zeng**  
https://github.com/zwgandr07/SI507_zwgandr_healthkit

A small Streamlit dashboard with real PMData examples, Apple Health upload,
trends, two-period comparisons, and daily record exploration. No AI API key,
account, database, or personal health file is required to run the sample.

## Install and start

Requires Python **3.11–3.13** and pip. Run from the repository root.

### Windows PowerShell

```powershell
git clone https://github.com/zwgandr07/SI507_zwgandr_healthkit.git
cd SI507_zwgandr_healthkit
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/verify_data.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

### macOS / Linux

```bash
git clone https://github.com/zwgandr07/SI507_zwgandr_healthkit.git
cd SI507_zwgandr_healthkit
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/verify_data.py
.venv/bin/python -m pytest -q
.venv/bin/python -m streamlit run streamlit_app.py
```

Open **http://127.0.0.1:8501**. With the source ZIP, extract into a new folder
instead of cloning, then follow the environment/install commands. After dependency
installation, sample exploration and tests work offline.

## Three interactions

1. **Overview:** choose dates and a metric; view observed-day means, a trend,
   a seven-day moving mean, coverage, and a paired-measure scatter plot.
2. **Compare periods:** select two windows; compare observed-day means, change,
   and coverage. This directly uses the binary-search/prefix-sum time index.
3. **Records & quality:** filter metrics, inspect missing days and sources,
   rank changes from recent history, and download the selected daily CSV.

The public sample has steps, principal-session sleep duration, resting heart
rate, and Fitbit active minutes. Apple uploads additionally support body weight
and sample-average heart rate when present.

## Data

The real **PMData p01** sample contains **219,447 raw observations** normalized
into **606 daily records**, 2019-11-01 through 2020-03-31. Five original JSON
files are included in data/pmdata_p01_source.zip; no download is required.

```bash
python scripts/fetch_pmdata.py
python scripts/verify_data.py
```

The first command rebuilds the daily CSV offline. The second checks its hash
and all raw-member hashes. Original sources, attribution and license notes:
[data/SOURCE.md](data/SOURCE.md). Paper: https://doi.org/10.1145/3339825.3394926 .

On iPhone: Health → profile → Export All Health Data. Select **Upload my data**
and upload export.zip or export.xml; choose the analysis dates after import.
An optional exact device-source name overrides the automatic selection.
Uploads stay in the current server session, are not written to disk or cached
globally, and are not sent to an AI service. A hosted server still receives
your file, so use a server you trust. Missing dates are never zero-filled.

Normalized CSV uploads require subject,date,metric,value,unit,source columns.
See SPEC.md for canonical units, validation, date handling, and source selection.

## Algorithm and validation

A dictionary of sorted time series with prefix sums supports O(log n) interval
statistics after O(n log n) construction. The baseline scans O(n) records per
query. The suite includes **32 tests**, an independent scan oracle, edge cases,
data reconstruction, and all three Streamlit interaction modes.

```bash
python -m pytest -q
python -m pytest tests/test_index.py::test_falsification_index_matches_scan -v
python scripts/benchmark.py
```

The benchmark separates real data from explicitly labeled synthetic scaling
workloads. Tests use synthetic fixtures for edge cases; the app sample is real.
See [SPEC.md](SPEC.md) and [docs/VALIDATION.md](docs/VALIDATION.md).

## Files and submission

Ready-to-submit check-in: [HealthKit_Checkin.pdf](submission_materials/HealthKit_Checkin.pdf).
Chinese handoff checklist: [HealthKit_Final_Submission_Guide.pdf](submission_materials/HealthKit_Final_Submission_Guide.pdf).
The final recording must be made by the student; the provided script is preparation.

| Location | Purpose |
| --- | --- |
| streamlit_app.py | The three-page interface |
| healthkit/models.py | Domain records, dataset, time index |
| healthkit/io.py | CSV / Apple XML / ZIP ingestion |
| healthkit/analysis.py | Comparisons, rankings, exports |
| scripts/ | Rebuild data, check hashes, benchmark |
| tests/ | Core, algorithm, importer, and interface tests |
| SPEC.md; AI_LOG.md | Contracts and AI-assisted build log |
| docs/SUBMISSION.md | Canvas submission checklist |
| docs/VIDEO_SCRIPT.md | Your 3–5 minute recording guide |
| deploy/HEALTHKIT.md | Optional health.zwgandr.cn deployment |

This app explores device estimates and recorded changes, not diagnoses or
population health norms. The sample is one historical participant. Apple import
does not reproduce Apple's private device-priority rules; same-source partial
overlaps and DST elapsed-time corrections are documented limitations.

The course repository excludes the unrelated legacy PHP site. Domain deployment
is separate from local grading. AI-assisted development is disclosed in AI_LOG.md.
