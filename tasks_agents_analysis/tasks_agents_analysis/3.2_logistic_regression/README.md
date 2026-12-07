# 3.2 Multivariable logistic regression per agent

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Holding the other features fixed, fix size lowers mini-SWE-agent's odds (OR 0.63 per doubling), multi-file fixes and many tests lower ami-agent's; clarity has no independent effect for any agent.

## Question

Which task properties matter for each agent once the others are held fixed?

## Why this analysis

Several features overlap (bigger fixes have more files and tests; unclear issues are larger, 1.7). A model with all of them at once estimates each feature's own contribution and tells which single-feature patterns in 3.1 are real and which are borrowed from another feature.

## Data and method

- 274 gold-passing tasks; one logistic regression per agent:
  resolved ~ log₂ fix lines + (≥ 2 files) + log₂ F2P tests + (clarity ≥ 1) + (file named or in trace) +
  (complete solution in issue) + (feature request).
- Standard errors clustered by repository, because tasks from one repository are not independent
  (Cameron & Miller 2015).
- Odds ratios (OR) with 95% CIs; for log₂ terms the OR is per doubling.

## Figures

### Figure 1. Odds ratios per feature and agent

![Odds ratios per feature and agent](odds_ratios.png)

Point = odds ratio (log scale), bar = 95% CI (repo-clustered); filled = p < 0.05; dashed line = no effect.

**How to read it:** Points left of the dashed line lower the odds of success, points right of it raise them; a bar crossing the line is not significant.

## Result

- **mini-SWE-agent:** fix lines OR 0.63 (0.52–0.76, p = 1.5e-06);
  ≥ 2 files 0.98 (p = 0.95); F2P tests 0.75 (p = 0.038);
  clarity ≥ 1 0.79 (p = 0.52); solution in issue 2.24 (p = 0.086).
- **ami-agent:** fix lines OR 0.96 (0.81–1.13, p = 0.6);
  ≥ 2 files 0.38 (p = 0.0017); F2P tests 0.67 (p = 0.00064);
  clarity ≥ 1 1.07 (p = 0.79); solution in issue 2.25 (p = 0.054).
- **TianxiCode:** fix lines OR 0.78 (0.64–0.94, p = 0.01);
  ≥ 2 files 1.66 (p = 0.15); F2P tests 1.12 (p = 0.36);
  clarity ≥ 1 1.27 (p = 0.49); solution in issue 2.24 (p = 0.26).
- **Clarity has no independent effect for any agent**: the raw clarity pattern of mini-SWE-agent (3.1) is
  explained by size and tests. A complete solution in the issue roughly doubles the odds, at the edge of
  significance.

## Tables

### Table 1. Odds ratios (95% CI)

One row per feature, one column per agent; * = p < 0.05.

**How to read it:** Example: an OR of 0.63 for fix lines means each doubling of the fix multiplies the odds of success by 0.63.

| term | mini-SWE-agent | ami-agent | TianxiCode |
|---|---|---|---|
| fix lines (×2) | 0.63 (0.52–0.76) * | 0.96 (0.81–1.13) | 0.78 (0.64–0.94) * |
| ≥ 2 files | 0.98 (0.54–1.78) | 0.38 (0.21–0.70) * | 1.66 (0.84–3.29) |
| F2P tests (×2) | 0.75 (0.57–0.98) * | 0.67 (0.53–0.84) * | 1.12 (0.87–1.45) |
| clarity ≥ 1 | 0.79 (0.38–1.62) | 1.07 (0.65–1.77) | 1.27 (0.65–2.50) |
| file named / in trace | 1.06 (0.48–2.36) | 0.82 (0.41–1.64) | 2.26 (0.92–5.55) |
| solution in issue | 2.24 (0.89–5.62) | 2.25 (0.99–5.14) | 2.24 (0.54–9.18) |
| feature request | 0.80 (0.43–1.47) | 0.94 (0.50–1.75) | 0.74 (0.36–1.51) |

*Also as CSV: [`odds_ratios.csv`](odds_ratios.csv).*

### Table 2. Model output

Odds ratio, CI bounds and p-value for every term and agent.

**How to read it:** The same numbers in long format, for further use.

| agent | term | OR | lo | hi | p |
|---|---|---|---|---|---|
| mini-SWE-agent | fix lines (×2) | 0.63 | 0.52 | 0.76 | 0 |
| mini-SWE-agent | ≥ 2 files | 0.98 | 0.54 | 1.78 | 0.95 |
| mini-SWE-agent | F2P tests (×2) | 0.75 | 0.57 | 0.98 | 0.04 |
| mini-SWE-agent | clarity ≥ 1 | 0.79 | 0.38 | 1.62 | 0.52 |
| mini-SWE-agent | file named / in trace | 1.06 | 0.48 | 2.36 | 0.88 |
| mini-SWE-agent | solution in issue | 2.24 | 0.89 | 5.62 | 0.09 |
| mini-SWE-agent | feature request | 0.8 | 0.43 | 1.47 | 0.47 |
| ami-agent | fix lines (×2) | 0.96 | 0.81 | 1.13 | 0.6 |
| ami-agent | ≥ 2 files | 0.38 | 0.21 | 0.7 | 0 |
| ami-agent | F2P tests (×2) | 0.67 | 0.53 | 0.84 | 0.0006 |
| ami-agent | clarity ≥ 1 | 1.07 | 0.65 | 1.77 | 0.79 |
| ami-agent | file named / in trace | 0.82 | 0.41 | 1.64 | 0.58 |
| ami-agent | solution in issue | 2.25 | 0.99 | 5.14 | 0.05 |
| ami-agent | feature request | 0.94 | 0.5 | 1.75 | 0.84 |
| TianxiCode | fix lines (×2) | 0.78 | 0.64 | 0.94 | 0.01 |
| TianxiCode | ≥ 2 files | 1.66 | 0.84 | 3.29 | 0.15 |
| TianxiCode | F2P tests (×2) | 1.12 | 0.87 | 1.45 | 0.36 |
| TianxiCode | clarity ≥ 1 | 1.27 | 0.65 | 2.5 | 0.49 |
| TianxiCode | file named / in trace | 2.26 | 0.92 | 5.55 | 0.08 |
| TianxiCode | solution in issue | 2.24 | 0.54 | 9.18 | 0.26 |
| TianxiCode | feature request | 0.74 | 0.36 | 1.51 | 0.41 |

*Also as CSV: [`coefficients.csv`](coefficients.csv).*

## References

- Cameron, A. C. & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference. Journal of Human Resources 50(2), 317–372.

