# HealthKit

SI 507 capstone · Tangxuan Zeng

Explore daily wearable measurements in Streamlit. Start with the bundled Fitbit sample or upload an Apple Health export.

## Run locally

Use Python 3.11–3.13. Run the commands for your platform.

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

Open http://127.0.0.1:8501.

## Use the dashboard

| View | What to do |
| --- | --- |
| Overview | Choose a date range and metric. Read the daily trend and average. A card marked `29/30 days` uses 29 recorded days in a 30-day window. |
| Compare periods | Set periods A and B. Check the change in average (B minus A) alongside the coverage for each period. |
| Records & quality | Choose metrics, inspect missing dates and sources, and export the filtered table. |

For Apple Health, choose **Profile → Export All Health Data** on iPhone. Select **Upload my data** and open the ZIP or XML. The app processes uploads in server memory. A local run keeps the file on your computer.

## Data and tests

The sample covers one PMData participant (p01) from November 2019 through March 2020. Five Fitbit files contain 219,447 source observations, which yield 606 daily records. The raw files are bundled so the daily CSV can be rebuilt offline. [Source and license](data/SOURCE.md)

With the project environment active, run:

```bash
python scripts/fetch_pmdata.py
python scripts/verify_data.py
python -m pytest tests/test_index.py::test_falsification_index_matches_scan -v
python scripts/benchmark.py
```

The focused test compares the time index with a direct scan. The benchmark measures repeated date queries on the sample and on larger synthetic series.

[Specification](SPEC.md) · [AI log](AI_LOG.md) · [Validation results](docs/VALIDATION.md) · [Check-in PDF](submission_materials/HealthKit_Checkin.pdf) · [Submission checklist](docs/SUBMISSION.md)
