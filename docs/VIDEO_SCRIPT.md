# Recording guide and four-minute script

Record your screen while YOU speak. This file is preparation, not the required
video. Show the actual app and terminal; slides are optional and unnecessary.
Aim for 3:45–4:30, within the required 3–5 minutes. Enlarge terminal text.
Use public p01 data only. Do not display personal health files or credentials.

## Before recording

Run `python -m streamlit run streamlit_app.py`. Open the browser at localhost:8501.
Open SPEC.md and tests/test_index.py. Prepare a terminal at the repository root.
Keep these commands ready:

```
python scripts/benchmark.py
python -m pytest tests/test_index.py::test_falsification_index_matches_scan -v
```

## 0:00–1:40 — system running, all three interactions

**Screen:** Overview, select Steps and Sleep duration. Compare periods, then
Records & quality. Filter measures to Steps and Sleep duration; show blank cells.

My project is HealthKit, a small dashboard for understanding recorded health
patterns. It uses a real sample from PMData and also accepts Apple Health
exports. I kept the project focused on data exploration, with no AI service or
account system.

The sample contains one participant over five months. The importer processes
219,447 original samples into 606 daily measurements. Here I can choose a date
range and a metric. The overview shows the observed-day mean, a trend, and
recording coverage. Coverage does not tell us whether the watch was worn all day.

The second interaction compares two periods. It shows the mean in each period,
their difference, and the number of observed days. A missing day is not counted
as zero, so the denominator is visible.

The third interaction is record exploration. I can filter the measures, inspect
daily values, see missing observations, and export the selected table. The data
quality section also ranks changes relative to the previous fourteen days. This
is descriptive, not a medical diagnosis.

## 1:40–2:45 — DS&A decision and an input/scale comparison

**Screen:** models.py or SPEC complexity table; run scripts/benchmark.py.

My main decision is to store each participant and metric in a sorted time index
with prefix sums. I use binary search to find the two date boundaries. Subtracting
two prefix sums gives the range total; dividing by the observed count gives its
mean. Construction costs n log n, while each statistics query costs log n.

The alternative scans all records for every query, which costs n per query. Both
should return the same answer. For one query on a short series, scanning is simple
and the index may not repay its build cost. Repeated date-window comparisons favor
the index. The benchmark reports the real 152-day series separately from clearly
labeled synthetic scaling inputs. On this small real sample both approaches are
already fast, so I do not claim the dashboard requires a huge-data algorithm.

## 2:45–3:35 — falsification line and its running test

**Screen:** read SPEC.md section 4; show the test body, run the prepared pytest command.

My falsification line is: If any inclusive date-range query returns a different
observed-day count, sum, or mean than an independent scan of the same validated
records, within an absolute numeric tolerance of one millionth, the indexed-query
contract is broken.

This test builds unsorted observations with missing dates, then checks three
hundred deterministic random intervals against a separately written scan. It
compares counts, totals, means, and the returned dates. This would detect a
plausible bug such as using the wrong binary-search boundary and dropping the
last date. I can run it now and show that it passes.

## 3:35–4:05 — one limitation

**Screen:** Records & quality, Import details and limitations.

One limitation is that the import does not reproduce Apple's private device
priority rules. I choose one source per metric to avoid adding phone and watch
totals together, and union overlapping sleep records. Partial overlaps within
one source and elapsed durations across daylight saving changes remain
limitations. Also, this public sample is one person, so it supports a working
demonstration, not a population health conclusion.

I used AI assistance to build and test parts of the project and recorded that
work in AI_LOG.md. The algorithm, data contracts, and tests are documented so
that I can explain what the program actually guarantees.
