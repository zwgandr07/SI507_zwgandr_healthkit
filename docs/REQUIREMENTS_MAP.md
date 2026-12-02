# Course requirement mapping

The current capstone_proposal_checkin.pdf and capstone_final_deliverables.pdf
supersede the original specification's milestone schedule, peer audit, and written
defense. Other original requirements remain applicable.

| Category | Delivered evidence | Intended level |
| --- | --- | --- |
| Source and Structure | Real PMData raw/daily data plus a distinct Apple XML ingestion path; cleaning, units, source deduplication, sleep union; related domain classes and modules | Strong target |
| Contract and Spec | Four SPEC sections; exact fields, missingness, date/device rules; algorithm alternative; explicit measurable falsification condition and limitations | Strong target |
| Eval Quality | 32 pytest cases including independent scan oracle, boundary-error discriminator, missing-vs-zero, source overlap, sleep union, raw-data reconstruction, three UI modes | Strong target |
| Complexity and Scale | Measured real-series timing and separately labeled synthetic scaling; explicit ingestion and memory costs | Minimum, with extra timing evidence; no claim that naive methods fail on the real 152-day sample |
| User and Insight | Clean three-page Streamlit interface, date/metric selection, period means and coverage, record export and relative changes | Strong target |

Target A requires minimum across all five and Strong in at least four. These
are intended rubric matches, not an assertion of the instructor's final grade.

An example real-data insight: for p01, March 2–16 versus March 17–31, 2020,
mean steps decrease from 10,997.47 to 8,393.67 while recorded sleep changes
from 5.95 to 6.31 hours. Sleep coverage differs (14 vs 15 observed days).
This illustrates why a useful comparison shows denominators and avoids assuming
that reduced steps imply reduced sleep or any causal/medical conclusion.
