# 1.9 Per-repository profiles

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** The 12 largest repositories differ strongly in how clearly issues are written (from 86% fully clear in keras to 0% in llama_deploy), but not significantly in fix size.

## Question

Do repositories differ in fix size, issue clarity, tests and environment health (gold patch passing)?

## Why this analysis

Repository bundles many things at once: codebase size and style, issue-writing culture, test setup and how likely the code was in a model's training data. If repositories differ in these, repository is a confounder, and Level 3 models use standard errors clustered by repository and leave-one-repository-out checks (3.11).

## Data and method

- The 12 repositories with at least 7 tasks (150 tasks).
- Per repository: median gold fix lines and files, share of clarity-0 issues, share with a reproducible
  example, median F2P tests, share of gold patches passing on our server.
- Kruskal–Wallis tests across these repositories for fix lines, clarity and F2P (Kruskal & Wallis 1952).

## Figures

### Figure 1. Profile of the largest repositories

![Profile of the largest repositories](repositories.png)

Rows = repositories, columns = measures; the printed value is the raw number, the cell colour is the repository's rank within its column (dark = high), so columns with different units share one colour scale.

**How to read it:** Read down a column to compare repositories on one measure; a column with very mixed colours is where repositories differ most.

## Result

- **Clarity differs strongly by repository** (Kruskal–Wallis p = 8e-05): 86% of
  keras issues are fully clear against 0% of llama_deploy issues.
- Fix size does not differ significantly across these repositories (p = 0.3); F2P counts:
  p = 0.04.
- Environment health differs: only 57% of xarray gold patches pass on our server (1.10).
- Consequence: repository is a confounder for clarity effects, so every Level 3 model clusters by repository.

## Tables

### Table 1. Repository profiles

The numbers behind the figure, one row per repository.

**How to read it:** Compare rows; `gold_passes_pct` below 100 means some tasks cannot be solved in our environment.

| repo | tasks | median fix lines | median fix files | clarity0 pct | reproducible pct | median f2p | gold passes pct |
|---|---|---|---|---|---|---|---|
| conan-io/conan | 30 | 16 | 1 | 16.7 | 26.7 | 2 | 96.7 |
| aws-cloudformation/cfn-lint | 26 | 16 | 1 | 57.7 | 88.5 | 1 | 100 |
| deepset-ai/haystack | 16 | 33 | 2 | 37.5 | 25 | 2 | 100 |
| matplotlib/matplotlib | 12 | 17 | 1 | 75 | 83.3 | 1 | 100 |
| reflex-dev/reflex | 12 | 21 | 2 | 41.7 | 50 | 2.5 | 100 |
| instructlab/instructlab | 11 | 90 | 2 | 9.1 | 27.3 | 3 | 100 |
| run-llama/llama_deploy | 8 | 56.5 | 4 | 0 | 12.5 | 2.5 | 75 |
| keras-team/keras | 7 | 35 | 3 | 85.7 | 71.4 | 1 | 100 |
| pvlib/pvlib-python | 7 | 84 | 2 | 42.9 | 57.1 | 3 | 100 |
| pdm-project/pdm | 7 | 23 | 3 | 42.9 | 85.7 | 1 | 100 |
| pydata/xarray | 7 | 14 | 2 | 42.9 | 57.1 | 2 | 57.1 |
| streamlink/streamlink | 7 | 20 | 1 | 28.6 | 85.7 | 3 | 100 |

*Also as CSV: [`profiles.csv`](profiles.csv).*

## References

- Kruskal, W. H. & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. JASA 47(260), 583–621.

