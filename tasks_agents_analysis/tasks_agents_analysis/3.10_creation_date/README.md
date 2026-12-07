# 3.10 Issue creation date vs success

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** No agent's success changes with the issue date (mini-SWE-agent OR 1.058 per 30 days, ami-agent OR 1.014 per 30 days, TianxiCode OR 1.016 per 30 days).

## Question

Are newer tasks solved less often? A drop over time would be a contamination signal (older tasks more likely in training data).

## Why this analysis

Avoiding contamination is why SWE-bench-Live collects recent issues (Zhang et al. 2025). A within-benchmark date trend is a cheap check, complementary to the patch-level evidence (2.5, 3.8).

## Data and method

- Gold-passing tasks by creation month (2024-10 to 2025-03).
- Per agent: logistic regression of success on creation date (days), adjusted for log₂ fix lines and log₂ F2P,
  repository-clustered standard errors; OR per 30 days with 95% CI.

## Figures

### Figure 1. Resolved share by issue month

![Resolved share by issue month](date.png)

Points = % resolved per month and agent; labels = adjusted OR per 30 days.

**How to read it:** A line falling to the right would mean newer tasks are harder for that agent.

## Result

- **mini-SWE-agent:** OR 1.058 per 30 days (0.923–1.213, p = 0.421).
- **ami-agent:** OR 1.014 per 30 days (0.888–1.158, p = 0.838).
- **TianxiCode:** OR 1.016 per 30 days (0.859–1.203, p = 0.849).
- No trend. Six months is a short window and the models' training cut-offs are not known here, so this check
  cannot rule leakage in or out; the evidence on leakage comes from 2.5 and 3.8.

## Tables

### Table 1. Resolved share per month

Percentage resolved per agent and month, with tasks per month.

**How to read it:** Months have about 45 gold-passing tasks, so month-to-month swings of ±10 points are noise.

| month | mini-SWE-agent | ami-agent | TianxiCode | tasks |
|---|---|---|---|---|
| 2024-10 | 30.6 | 65.3 | 69.4 | 49 |
| 2024-11 | 42.2 | 53.3 | 86.7 | 45 |
| 2024-12 | 57.8 | 71.1 | 60 | 45 |
| 2025-01 | 47.5 | 57.5 | 92.5 | 40 |
| 2025-02 | 44.7 | 61.7 | 78.7 | 47 |
| 2025-03 | 45.8 | 70.8 | 70.8 | 48 |

*Also as CSV: [`monthly.csv`](monthly.csv).*

### Table 2. Date effect

Adjusted odds ratio per 30 days, 95% CI and p per agent.

**How to read it:** OR = 1 means no change over time.

| agent | OR per 30 days | lo | hi | p |
|---|---|---|---|---|
| mini-SWE-agent | 1.06 | 0.92 | 1.21 | 0.42 |
| ami-agent | 1.01 | 0.89 | 1.16 | 0.84 |
| TianxiCode | 1.02 | 0.86 | 1.2 | 0.85 |

*Also as CSV: [`date_effect.csv`](date_effect.csv).*

## References

- Zhang, L. et al. (2025). SWE-bench Goes Live! NeurIPS 2025 Datasets & Benchmarks. arXiv:2505.23419.

