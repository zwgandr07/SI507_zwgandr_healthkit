# Public sample provenance

**Dataset:** PMData: A Sports Logging Dataset (Thambawita et al., MMSys 2020).

- Publisher: https://datasets.simula.no/pmdata/
- Original OSF project: https://osf.io/vx4bk/
- Paper: https://doi.org/10.1145/3339825.3394926
- Only participant **p01**, OSF Storage → pmdata → p01 → fitbit, is included.
- Downloaded the fitbit-folder ZIP from that original OSF project on 2026-12-01
  (America/New_York); retained the five unmodified JSON members named in manifest.json.
- `pmdata_p01_source.zip` is a repackaged subset, not a simulated export.
- `pmdata_daily.csv` is a derived daily table; transformations are in SPEC.md and
  scripts/fetch_pmdata.py. It has 606 records and four measures over 152 calendar days.
- The raw subset has 219,447 samples, mostly minute-level step measurements.
- `manifest.json` includes member SHA-256 hashes and the derived CSV hash.

## Attribution and terms

The current publisher landing page lists Creative Commons Attribution 4.0:
https://creativecommons.org/licenses/by/4.0/ . The original paper and older OSF
wiki text identify Attribution-NonCommercial 4.0:
https://creativecommons.org/licenses/by-nc/4.0/ . This project uses the data for
noncommercial coursework, includes attribution, and describes the transformations,
satisfying the more restrictive older terms as well. Verify upstream terms before
commercial redistribution. The code's MIT license does not relicense the data.

Suggested citation:

Thambawita, V., et al. (2020). PMData: A Sports Logging Dataset. Proceedings of
the 11th ACM Multimedia Systems Conference, 231–236. DOI:10.1145/3339825.3394926.

## Reproduce

```
python scripts/fetch_pmdata.py
python scripts/verify_data.py
```

No account, API key, or network connection is needed for the included sample.
To obtain the original files yourself, follow the publisher's OSF link and
download p01/fitbit as a ZIP, then run:

```
python scripts/fetch_pmdata.py --archive path/to/fitbit-archive.zip
```

The full official pmdata.zip is also accepted, extracting only p01's five files
in memory. No data belonging to the student or website visitors is distributed.
