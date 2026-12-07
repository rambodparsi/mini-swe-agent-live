# All 300 SWE-bench-Live lite tasks

[Sampling overview](../README.md)

Short profile of the whole benchmark by issue features.

All features come from the issue text (`problem_statement`) only: task type and clarity are GPT-5.1 labels judged
from the issue (SWE-PolyBench classes; SWE-bench Verified Q1.1 scale, 0 = well specified), the other features are
scripted (`task_analysis/T2`, `T3`).

![Task profile](profile.png)

(a) Tasks per task type, split by clarity (numbers on segments of at least 6% of the tasks). (b) Issue length in words
(log scale), dashed line = median. (c) Share of issues with each property. (d) Tasks per creation month.

## Task type × clarity

| task type | clear (0) | not clear (1–3) | total |
|---|---|---|---|
| bug fix | 88 | 109 | 197 |
| feature request | 15 | 78 | 93 |
| refactor/other | 2 | 8 | 10 |
| total | 105 | 195 | 300 |

**How to read it:** rows = task type, columns = clarity (clear = 0, not clear = 1–3); the last row and column are totals.
The strata of the sample are the cells of this table, with refactoring and other pooled.

## Issue length (words)

| min | q1 | median | q3 | max |
|---|---|---|---|---|
| 2 | 96.75 | 151 | 252.5 | 4,418 |

## Issue content

| property | tasks | pct |
|---|---|---|
| code block | 198 | 66 |
| traceback | 42 | 14 |
| expected vs actual | 43 | 14.3 |
| links a PR/commit | 13 | 4.3 |

**How to read it:** each row is independent; an issue can have several properties.

## Repositories

70 repositories; the largest:



## Creation month

| month | tasks |
|---|---|
| 2024-10 | 50 |
| 2024-11 | 50 |
| 2024-12 | 50 |
| 2025-01 | 50 |
| 2025-02 | 50 |
| 2025-03 | 50 |

*Tables also as CSV in this folder.*