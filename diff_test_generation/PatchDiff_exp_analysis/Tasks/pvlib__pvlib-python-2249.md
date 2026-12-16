# pvlib__pvlib-python-2249

Bug, 115 words · [pvlib/pvlib-python](https://github.com/pvlib/pvlib-python) · issue [#2077](https://github.com/pvlib/pvlib-python/issues/2077) · PR [#2249](https://github.com/pvlib/pvlib-python/pull/2249)

Source: the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`. Field definitions and the cross-task table are in [Task_content_summary.md](Task_content_summary.md).

- **Summary:** `julian_day_dt()` gives the wrong Julian day for a date before 1582.
- **Reproduction / failing test:** test case. It gives the call with `year = 837, month = 4, day = 10, hour = 7, minute = 12`; the issue says "result is 2026867.8", while "expected result in table A4.1 is 2026871.8". The source is NREL's published table A4.1. The table itself is only in screenshots.
- **Current behaviour:** stated, as an exact value.
- **Expected behaviour:** stated, as an exact value.
- **Location hints:** `julian_day_dt()`.
- **Suggested fix:** a hint only: "Perhaps this has something to do with the gregorian / julian date cutoff?"
- **Scope:** one failing date; "All of the other tests complete as expected."
