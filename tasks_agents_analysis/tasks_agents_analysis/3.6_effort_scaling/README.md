# 3.6 Effort scaling with task size

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** From the smallest to the largest fixes, ami-agent's median steps grow ×2.0 and TianxiCode's ×2.0, but mini-SWE-agent's only ×1.2.

## Question

Do agents put more effort into bigger tasks? Does mini-SWE-agent's sensitivity to fix size (3.3) come from not adapting its effort?

## Why this analysis

This is the candidate mechanism behind 3.3: an agent that spends the same few steps on a 300-line task as on a 3-line task is likely to stop before it has changed everything. Combined with 2.9 (mini-SWE-agent is never cut off), it shows whether early stopping is the agent's own decision.

## Data and method

- Gold-passing tasks with a step count; steps as each agent counts them, so effort is compared as growth within
  an agent, not as levels between agents.
- Median steps per fix-size quartile, divided by the agent's first-quartile median.
- Per agent: Spearman ρ between fix lines and steps, and an OLS slope of log₂ steps on log₂ fix lines with
  repository-clustered 95% CIs (slope 0 = effort does not grow; 1 = proportional).

## Figures

### Figure 1. How effort grows with fix size

![How effort grows with fix size](effort_scaling.png)

(a) Median steps per fix-size quartile ÷ the agent's Q1 median; labels give the raw Q1 → Q4 medians. (b) Effort–size slope with 95% CI.

**How to read it:** A line that stays near 1 in (a), or a slope near 0 in (b), is an agent that does not work harder on bigger tasks.

## Result

- **mini-SWE-agent:** median 10 → 12 steps from Q1 to Q4
  (×1.2); slope 0.07 (0.04–0.10),
  Spearman ρ = 0.32.
- **ami-agent:** median 49 → 96 steps from Q1 to Q4
  (×2.0); slope 0.14 (0.06–0.22),
  Spearman ρ = 0.26.
- **TianxiCode:** median 23 → 45.5 steps from Q1 to Q4
  (×2.0); slope 0.17 (0.13–0.22),
  Spearman ρ = 0.51.
- mini-SWE-agent barely increases its effort on larger fixes even though it was far from its limits (2.9): it
  decides early that it is done. This explains its steep size effect (3.3) and its missed files (3.9).

## Tables

### Table 1. Effort vs fix size per agent

Spearman ρ, regression slope with CI, median steps per quartile and the Q4/Q1 ratio.

**How to read it:** Compare `Q4_over_Q1` and `slope` between agents; ignore absolute step counts across agents.

| agent | spearman rho | spearman p | slope | slope lo | slope hi | median steps Q1 | median steps Q2 | median steps Q3 | median steps Q4 | Q4 over Q1 |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-SWE-agent | 0.32 | 0 | 0.07 | 0.04 | 0.1 | 10 | 10 | 11.5 | 12 | 1.2 |
| ami-agent | 0.26 | 0 | 0.14 | 0.06 | 0.22 | 49 | 61 | 79 | 96 | 1.96 |
| TianxiCode | 0.51 | 0 | 0.17 | 0.13 | 0.22 | 23 | 28 | 35 | 45.5 | 1.98 |

*Also as CSV: [`effort_scaling.csv`](effort_scaling.csv).*

