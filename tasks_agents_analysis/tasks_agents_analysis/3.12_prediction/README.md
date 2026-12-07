# 3.12 Predicting success before running

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** From task features alone, success is predictable for mini-SWE-agent (AUC 0.764) and least for TianxiCode (AUC 0.592).

## Question

How much of each agent's success can be predicted from the task alone, before running the agent?

## Why this analysis

Practical: task triage (which tasks to send to which agent). Analytical: a high AUC means the agent's success is governed by the measured task properties; a low AUC means it depends on something else (repository knowledge, leakage, chance).

## Data and method

- Per agent, logistic regression (scikit-learn, standardised inputs) on the seven features of 3.2; nothing from
  the agent's run is used.
- Out-of-fold predictions from 5-fold stratified cross-validation, repeated with 20 random splits; AUC = area
  under the ROC curve (Hanley & McNeil 1982), mean and 2.5–97.5th percentile over the splits.

## Figures

### Figure 1. ROC curves of the task-only models

![ROC curves of the task-only models](prediction.png)

Curves from the first split; diagonal = chance (AUC 0.5); legend gives mean AUC and range over 20 splits.

**How to read it:** A curve further above the diagonal predicts better.

## Result

- **mini-SWE-agent:** AUC 0.764 (0.75–0.773).
- **ami-agent:** AUC 0.689 (0.674–0.705).
- **TianxiCode:** AUC 0.592 (0.546–0.617).
- Task features explain mini-SWE-agent's success best and TianxiCode's least, which fits the view that
TianxiCode's success depends on something other than the measured task properties.

## Tables

### Table 1. Cross-validated AUC

Mean AUC and its 2.5–97.5th percentile range over 20 splits, per agent.

**How to read it:** 0.5 = chance, 0.7 = acceptable, 0.8 = good.

| agent | auc | low | high |
|---|---|---|---|
| mini-SWE-agent | 0.76 | 0.75 | 0.77 |
| ami-agent | 0.69 | 0.67 | 0.7 |
| TianxiCode | 0.59 | 0.55 | 0.62 |

*Also as CSV: [`auc.csv`](auc.csv).*

### Table 2. Standardised coefficients (fit on all tasks)

Effect of a one-standard-deviation change in each feature on the log-odds of success.

**How to read it:** Larger absolute values are more important features for that agent's prediction.

| agent | feature | standardised coef |
|---|---|---|
| mini-SWE-agent | fix lines (×2) | -0.94 |
| mini-SWE-agent | ≥ 2 files | -0.02 |
| mini-SWE-agent | F2P tests (×2) | -0.4 |
| mini-SWE-agent | clarity ≥ 1 | -0.11 |
| mini-SWE-agent | file named / in trace | 0.03 |
| mini-SWE-agent | solution in issue | 0.29 |
| mini-SWE-agent | feature request | -0.1 |
| ami-agent | fix lines (×2) | -0.1 |
| ami-agent | ≥ 2 files | -0.46 |
| ami-agent | F2P tests (×2) | -0.56 |
| ami-agent | clarity ≥ 1 | 0.03 |
| ami-agent | file named / in trace | -0.08 |
| ami-agent | solution in issue | 0.28 |
| ami-agent | feature request | -0.03 |
| TianxiCode | fix lines (×2) | -0.51 |
| TianxiCode | ≥ 2 files | 0.23 |
| TianxiCode | F2P tests (×2) | 0.16 |
| TianxiCode | clarity ≥ 1 | 0.11 |
| TianxiCode | file named / in trace | 0.33 |
| TianxiCode | solution in issue | 0.28 |
| TianxiCode | feature request | -0.13 |

*Also as CSV: [`coefficients.csv`](coefficients.csv).*

## References

- Hanley, J. A. & McNeil, B. J. (1982). The meaning and use of the area under a ROC curve. Radiology 143(1), 29–36.

