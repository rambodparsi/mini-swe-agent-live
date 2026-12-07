# Pool: 80 tasks

[Sampling overview](../README.md)

Pool for the sample: tasks whose gold patch passes and that all three agents (mini-SWE-agent, ami-agent, TianxiCode) resolve.

All features come from the issue text (`problem_statement`) only: task type and clarity are GPT-5.1 labels judged
from the issue (SWE-PolyBench classes; SWE-bench Verified Q1.1 scale, 0 = well specified), the other features are
scripted (`task_analysis/T2`, `T3`).

![Task profile](profile.png)

(a) Tasks per task type, split by clarity (numbers on segments of at least 6% of the tasks). (b) Issue length in words
(log scale), dashed line = median. (c) Share of issues with each property. (d) Tasks per creation month.

## Task type × clarity

| task type | clear (0) | not clear (1–3) | total |
|---|---|---|---|
| bug fix | 33 | 25 | 58 |
| feature request | 5 | 14 | 19 |
| refactor/other | 2 | 1 | 3 |
| total | 40 | 40 | 80 |

**How to read it:** rows = task type, columns = clarity (clear = 0, not clear = 1–3); the last row and column are totals.
The strata of the sample are the cells of this table, with refactoring and other pooled.

## Issue length (words)

| min | q1 | median | q3 | max |
|---|---|---|---|---|
| 2 | 91 | 140 | 238.75 | 869 |

## Issue content

| property | tasks | pct | all 300 pct |
|---|---|---|---|
| code block | 54 | 67.5 | 66 |
| traceback | 17 | 21.2 | 14 |
| expected vs actual | 12 | 15 | 14.3 |
| links a PR/commit | 2 | 2.5 | 4.3 |

**How to read it:** each row is independent; an issue can have several properties. `all_300_pct` is the same share in all 300 tasks.

## Repositories

40 repositories; the largest:



## Creation month

| month | tasks |
|---|---|
| 2024-10 | 10 |
| 2024-11 | 14 |
| 2024-12 | 17 |
| 2025-01 | 14 |
| 2025-02 | 12 |
| 2025-03 | 13 |

## How this pool differs from all 300 tasks

- **Clarity:** 50% fully clear vs 35% in all tasks; vague issues (clarity 2–3): 1 vs 21.
- **Task type:** 72% bug fixes vs 66%.
- **Traceback:** 21% vs 14%; code block 68% vs 66%.
- **Issue length:** median 140 vs 151 words.
- **Repositories:** 40 vs 70; months 10–17 tasks each.

*Tables also as CSV in this folder.*