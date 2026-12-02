# Validation record

Validated on Windows with Python 3.13.5, Streamlit 1.56.0, pandas 3.0.6,
Altair 6.0.0, and pytest 9.2.0. The source tree and data are portable Python;
the document-generation script is not required to run the submitted application.

## Functional checks

- `python scripts/fetch_pmdata.py`: 219,447 original samples → 606 daily records.
- `python scripts/verify_data.py`: all five source hashes and derived CSV verified.
- `python -m pytest -q`: **32 passed**. Actual stdout is in test_results.txt.
- Streamlit AppTest executes Overview, Compare periods, Records & quality,
  metric filtering, and the empty-upload state. Public sample and private-upload
  branches are kept separate.
- Browser inspection confirmed the real dashboard renders its sample cards,
  chart controls, daily trend, paired-measure plot, and sources without exceptions.
- `python scripts/benchmark.py` checks scan/index totals before recording timings.

## Fresh source check

A clean, allowlisted course directory was committed locally and exported with
`git archive` into a new empty directory. Running the tests there returned
**32 passed**, independent of the surrounding legacy PHP project and unrelated
files. No user health file, API key, MySQL server, or earlier analysis output was
required. This validates source packaging, imports, sample loading, and UI startup.

The host's Git clone helper could not create its Windows signal pipe, so that
step used a clean Git archive rather than claiming a successful network clone.
External installation/download access is restricted on this host. An additional
isolated virtual environment (no inherited system site-packages) was installed
from cached dependency wheels using the submitted requirements.txt. The same
fresh source directory then passed all 32 tests and the data checksum verifier
in that isolated environment. On a normal machine the README supplies the regular
pip installation commands; the local offline cache is not a runtime dependency.

## Environment-specific output

The restricted Windows host may print cleanup warnings for temporary directories
after Streamlit AppTest exits. Test assertions and process return code pass;
these messages are sandbox filesystem behavior, not hidden failed tests. The
captured test summary is the actual pytest stdout, not a manufactured screenshot.

## Deployment status

The app runs locally at http://127.0.0.1:8501 . The host's SSH entry point is a
disabled stub, so no server-side change or health.zwgandr.cn deployment is claimed.
Nginx/systemd templates and deployment instructions are provided separately.

## Remaining student actions

Review and understand the implementation, record the 3–5 minute video in your
own voice using VIDEO_SCRIPT.md, and submit the required Canvas items. No video
or Canvas submission is claimed by these tests.
