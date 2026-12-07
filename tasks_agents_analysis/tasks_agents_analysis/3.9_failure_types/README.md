# 3.9 Failure type vs fix size

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** On the largest fixes, 67% of mini-SWE-agent's and 72% of ami-agent's failures miss a gold file (vs 21% and 21% on the smallest): large-fix failures are incomplete fixes.

## Question

Why do agents fail on large tasks: because they miss files that must change, or because they change the right files wrongly?

## Why this analysis

Turns the size effect (3.3) into an explanation. If large-fix failures are mostly missing files, the agent stops too early (3.6); if they are wrong logic in the right files, the problem is reasoning about the change.

## Data and method

- Unresolved, non-empty patches on gold-passing tasks with at least one gold Python file.
- Each failure is "missed ≥ 1 gold file" (the patch does not touch every non-test `.py` file of the gold patch)
  or "all gold files, wrong fix".
- Share of each type within fix-size quartiles (Q1 1–9, Q2 10–24, Q3 24–63, Q4 64–1313 lines).

## Figures

### Figure 1. Why patches fail, by fix size

![Why patches fail, by fix size](failure_types.png)

Share of failed patches that miss a gold file (orange) or touch all gold files but fail (grey); number above = failures in the bin.

**How to read it:** A growing orange share from Q1 to Q4 means failures on large tasks are incomplete fixes.

## Result

- **mini-SWE-agent:** missed-file failures 21% (Q1) → 40% → 57% → 67% (Q4);
  53% overall.
- **ami-agent:** missed-file failures 21% (Q1) → 27% → 60% → 72% (Q4);
  51% overall.
- **TianxiCode:** missed-file failures 0% (Q1) → 6% → 47% → 43% (Q4);
  29% overall.
- On small fixes, failures are mostly wrong logic; on large fixes, mostly incomplete fixes. Together with 3.6:
  mini-SWE-agent stops after changing part of what is needed.

## Tables

### Table 1. Failure types per agent and fix-size quartile

Percentage of each failure type and number of failures per bin.

**How to read it:** Bins with few failures (e.g. TianxiCode Q1) are noisy.

| agent | quartile | all gold files, wrong fix | missed ≥ 1 gold file | failures | lines |
|---|---|---|---|---|---|
| ami-agent | Q1 | 78.6 | 21.4 | 14 | 1–9 |
| ami-agent | Q2 | 72.7 | 27.3 | 22 | 10–24 |
| ami-agent | Q3 | 40 | 60 | 25 | 24–63 |
| ami-agent | Q4 | 28.1 | 71.9 | 32 | 64–1313 |
| mini-SWE-agent | Q1 | 78.9 | 21.1 | 19 | 1–9 |
| mini-SWE-agent | Q2 | 60 | 40 | 30 | 10–24 |
| mini-SWE-agent | Q3 | 42.6 | 57.4 | 47 | 24–63 |
| mini-SWE-agent | Q4 | 32.7 | 67.3 | 55 | 64–1313 |
| TianxiCode | Q1 | 100 | 0 | 8 | 1–9 |
| TianxiCode | Q2 | 94.1 | 5.9 | 17 | 10–24 |
| TianxiCode | Q3 | 53.3 | 46.7 | 15 | 24–63 |
| TianxiCode | Q4 | 56.5 | 43.5 | 23 | 64–1313 |

*Also as CSV: [`failure_types.csv`](failure_types.csv).*

### Table 2. mini-SWE-agent failures on the largest fixes that missed files

Largest-quartile tasks where mini-SWE-agent's patch left out gold files, with the share of gold files it touched.

**How to read it:** Open the links to see which files the human fix changed that the agent did not.

| instance id | repo | gold lines | gold python files | files touched pct |
|---|---|---|---|---|
| [reflex-dev__reflex-4711](https://github.com/reflex-dev/reflex/pull/4711) | reflex-dev/reflex | 1313 | 7 | 57 |
| [kozea__weasyprint-2387](https://github.com/Kozea/WeasyPrint/pull/2387) | Kozea/WeasyPrint | 1201 | 11 | 18 |
| [pydata__xarray-9636](https://github.com/pydata/xarray/pull/9636) | pydata/xarray | 1131 | 9 | 11 |
| [dynaconf__dynaconf-1225](https://github.com/dynaconf/dynaconf/pull/1225) | dynaconf/dynaconf | 501 | 14 | 93 |
| [aws-cloudformation__cfn-lint-3789](https://github.com/aws-cloudformation/cfn-lint/pull/3789) | aws-cloudformation/cfn-lint | 452 | 6 | 0 |
| [instructlab__instructlab-2592](https://github.com/instructlab/instructlab/pull/2592) | instructlab/instructlab | 403 | 12 | 17 |
| [python-babel__babel-1164](https://github.com/python-babel/babel/pull/1164) | python-babel/babel | 386 | 9 | 56 |
| [jupyterlab__jupyter-ai-1022](https://github.com/jupyterlab/jupyter-ai/pull/1022) | jupyterlab/jupyter-ai | 373 | 5 | 60 |

*Also as CSV: [`mini_large_missed_files.csv`](mini_large_missed_files.csv).*

