# 1.3 Fix size profile

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** The median reference fix changes 26 lines (maximum 1,526); 18% change more than 100 lines and 66 tasks touch 4 or more files.

## Question

How large are the fixes the agents have to produce, measured on the gold (reference) patch: changed lines, files, hunks and functions?

## Why this analysis

Fix size turns out to be the strongest predictor of success (3.1–3.3), and it is heavy-tailed, so its distribution has to be known before it is modelled (log scale, quartiles). Multi-file fixes also test whether an agent finds every place that needs a change (2.6, 3.7).

## Data and method

- Source: `task_analysis/T4_fix_scope.csv`, computed from the dataset's `patch` (gold patch, tests excluded by
  the dataset) with `patch_scope()` in `minilab/scripts/task_tables.py`.
- Changed lines = added + removed lines; files = `diff --git` headers (also deleted, renamed, mode-only files);
  hunks = `@@` headers; functions = function/class names in hunk headers and changed `def`/`class` lines.
- Files are grouped as 1, 2–3 and 4 or more.

## Figures

### Figure 1. Gold fix size

![Gold fix size](fix_size.png)

(a) Changed lines per gold patch on a log scale; dashed line = median. (b) Number of changed files.

**How to read it:** Each step on the x-axis of (a) is ten times larger than the previous one; the long right tail are fixes of hundreds of lines (often generated or data files). In (b), the label over each bar gives tasks and share.

## Result

- **Median 26 changed lines** (quartiles 10–67, maximum
  1526); 18% of fixes change more than 100 lines and 19 change at most 2.
- **Files:** 117 tasks change 1 file, 117 change 2–3 and
  **66 change 4 or more**.
- The median fix has 4 hunks and touches 2 functions.
- Because the distribution spans three orders of magnitude, Level 3 uses log₂ of the changed lines (an odds
  ratio "per doubling") and fix-size quartiles.

## Tables

### Table 1. Fix size measures

Minimum, quartiles, median, maximum and mean of each size measure of the gold patch.

**How to read it:** Use median and quartiles; the means are pulled up by a few very large fixes.

| measure | min | q1 | median | q3 | max | mean |
|---|---|---|---|---|---|---|
| changed lines | 1 | 10 | 26 | 67 | 1,526 | 80.8 |
| lines added | 1 | 6 | 18 | 48.25 | 871 | 52.9 |
| lines removed | 0 | 1 | 5 | 18.25 | 902 | 28 |
| files | 1 | 1 | 2 | 3 | 60 | 3.4 |
| hunks | 1 | 2 | 4 | 7.25 | 192 | 8.2 |
| functions | 0 | 1 | 2 | 6 | 155 | 5.8 |

*Also as CSV: [`summary.csv`](summary.csv).*

### Table 2. The five largest fixes

Tasks with the most changed lines in the gold patch.

**How to read it:** Very large fixes are often schema or data updates (e.g. cfn-lint JSON schemas) rather than hand-written logic.

| instance id | repo | gold lines | gold files | task type |
|---|---|---|---|---|
| [python-telegram-bot__python-telegram-bot-4617](https://github.com/python-telegram-bot/python-telegram-bot/pull/4617) | python-telegram-bot/python-telegram-bot | 1526 | 60 | feature_request |
| [reflex-dev__reflex-4711](https://github.com/reflex-dev/reflex/pull/4711) | reflex-dev/reflex | 1313 | 7 | feature_request |
| [kozea__weasyprint-2387](https://github.com/Kozea/WeasyPrint/pull/2387) | Kozea/WeasyPrint | 1201 | 11 | bug_fix |
| [wemake-services__wemake-python-styleguide-3114](https://github.com/wemake-services/wemake-python-styleguide/pull/3114) | wemake-services/wemake-python-styleguide | 1193 | 3 | feature_request |
| [pydata__xarray-9636](https://github.com/pydata/xarray/pull/9636) | pydata/xarray | 1131 | 13 | bug_fix |

*Also as CSV: [`largest.csv`](largest.csv).*

### Table 3. The five smallest fixes

Tasks with the fewest changed lines.

**How to read it:** One- or two-line fixes; the hard part there is finding the line, not writing the change.

| instance id | repo | gold lines | gold files | task type |
|---|---|---|---|---|
| [aws-cloudformation__cfn-lint-3767](https://github.com/aws-cloudformation/cfn-lint/pull/3767) | aws-cloudformation/cfn-lint | 1 | 1 | bug_fix |
| [conan-io__conan-17366](https://github.com/conan-io/conan/pull/17366) | conan-io/conan | 1 | 1 | bug_fix |
| [cyclotruc__gitingest-134](https://github.com/cyclotruc/gitingest/pull/134) | cyclotruc/gitingest | 1 | 1 | bug_fix |
| [matplotlib__matplotlib-29285](https://github.com/matplotlib/matplotlib/pull/29285) | matplotlib/matplotlib | 1 | 1 | bug_fix |
| [reflex-dev__reflex-4510](https://github.com/reflex-dev/reflex/pull/4510) | reflex-dev/reflex | 1 | 1 | bug_fix |

*Also as CSV: [`smallest.csv`](smallest.csv).*

