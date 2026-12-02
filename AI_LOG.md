# AI assistance log

## 2026-12-01 — planning, implementation, and validation (America/New_York)

Asked ChatGPT/Codex to read the SI 507 check-in, final-deliverable instructions,
and complete original specification; assess public wearable data; and build a
health dashboard for health.zwgandr.cn with the required course artifacts.

Kept the use of genuine PMData records and Apple Health uploads, three Streamlit
exploration modes, domain objects, and a sorted time index with a scan baseline.
Changed the initial larger design after the user requested lower complexity and
explicitly removed the AI API chat feature. The delivered scope has no runtime
LLM calls, account system, disease prediction, or remote database dependency.

The assistant authored the Python modules, UI styling, tests, scripts, README,
SPEC, check-in draft, video script, and submission instructions. Kept code after
automated validation and a browser layout inspection; this does not assert that
the student has already reviewed or can explain every line. Tests led to fixing
a reversed-time test fixture; data rebuilding was factored into an in-memory
function so its result can be checked independently. Added explicit provenance,
missing-day semantics, one-device selection, and sleep-overlap tests rather than
claiming an exact reproduction of Apple's internal aggregation.

Public raw data were downloaded from the original OSF project. The included
sample is real p01 data; only test fixtures and labeled scaling workloads are
synthetic. Dependency/network restrictions required local preparation of test
dependencies. No personal health export, server secret, or AI API key is included.

Before presenting, the student should review the index, importer contracts,
test oracle, and limitations and record the required explanation in their own
voice. Add a new dated entry for future model-assisted sessions.
