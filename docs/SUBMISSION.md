# What to submit on Canvas

## Combined proposal and check-in

Due December 8, 2026, 11:59 PM (as stated in the assignment).

Submit ONE file: `submission_materials/HealthKit_Checkin.pdf`.
It includes direction, target grade A, the real data link, algorithm decision,
repository URL, actual terminal progress evidence, and the required confirmation.

## Final deliverables

Due December 13, 2026, 11:59 PM; accepted without late penalty through
December 20, 2026, 11:59 PM (as stated in the assignment).

Submit TWO items:

1. Repository URL: https://github.com/zwgandr07/SI507_zwgandr_healthkit
2. Your own 3–5 minute screen-recording video, uploaded as a file or a shareable link.

The source ZIP and this checklist are backups/help, not replacements for those
two required items. A website link alone is not the final submission. A script
or slides alone are not the video. `docs/VIDEO_SCRIPT.md` is ready for recording.

The video must cover, in order: all three interactions; the DS&A choice and
alternative with an input/scale comparison; the SPEC falsification sentence and
the test actually running; one limitation. The written defense and peer contract
audit have been superseded by the two current assignment notices.

## Repository audit

| Requirement | Location / evidence |
| --- | --- |
| Purpose, inputs, outputs | SPEC.md section 1 |
| Data contracts and assumptions | SPEC.md section 2 |
| Algorithm, alternative, complexity | SPEC.md section 3; models.py; benchmark.json |
| Concrete falsification condition | SPEC.md section 4; test_index.py |
| LLM build log | AI_LOG.md |
| Passing core and algorithm tests | tests/test_index.py, test_imports.py, test_analysis.py |
| Three interface interactions | streamlit_app.py; tests/test_app.py |
| Domain classes and invariants | DailyRecord, RangeStats, TimeIndex, HealthDataset |
| Real reproducible data | data/; scripts/fetch_pmdata.py; scripts/verify_data.py |
| Exact install/test/start commands | README.md |
| Fresh checkout verification | docs/VALIDATION.md |

## Before you submit

- Review the algorithm and tests so you can explain them personally.
- Confirm the repository opens for the instructor (public repository).
- Record and watch your own video once; check length and audible narration.
- Submit the check-in PDF and, at the final stage, the repository URL plus video.
- No instructor approval step is required for the combined check-in notice.
