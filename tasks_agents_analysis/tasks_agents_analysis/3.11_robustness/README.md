# 3.11 Robustness

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** mini-SWE-agent's fix-size odds ratio stays between 0.6 and 0.65 and the agent × size interaction stays significant (p ≤ 0.003) in every variant.

## Question

Do the main conclusions (fix size hurts mini-SWE-agent most; the agents differ in size sensitivity) hold when the data are changed?

## Why this analysis

Protects against three threats found earlier: two repositories with extreme results (conan and cfn-lint, 2.11), the choice of denominator (gold failures, 1.10), and any single repository driving the result.

## Data and method

- Re-fit the fix-size odds ratio of 3.2 and the interaction test of 3.3 on:
  (1) the main gold-passing tasks; (2) the same without conan and cfn-lint; (3) all tasks including gold
  failures; (4) leaving out each of the 10 repositories with ≥ 7 tasks in turn (median and min–max).

## Figures

### Figure 1. Fix-size odds ratio under each variant

![Fix-size odds ratio under each variant](robustness.png)

Point = OR per doubling of fix lines, bar = 95% CI (min–max for the leave-one-out row); interaction p in each row label.

**How to read it:** If the points and their order barely move between rows, the conclusion does not depend on those choices.

## Result

- Fix-size OR ranges across variants: mini-SWE-agent 0.6–0.65, ami-agent 0.92–0.96, TianxiCode 0.75–0.81.
- The agent × size interaction is significant in every variant (largest p = 0.003).
- The conclusions do not depend on conan/cfn-lint, on the denominator, or on any single repository.

## Tables

### Table 1. Key effects under each variant

Fix-size OR (95% CI or min–max) per agent and the interaction p, per variant.

**How to read it:** Compare each column across rows.

| variant | tasks | mini-SWE-agent | ami-agent | TianxiCode | interaction p |
|---|---|---|---|---|---|
| main: gold-passing tasks | 274 | 0.63 (0.52–0.76) | 0.96 (0.81–1.13) | 0.78 (0.64–0.94) | 0.0004 |
| without conan and cfn-lint | 219 | 0.60 (0.47–0.75) | 0.92 (0.77–1.10) | 0.75 (0.59–0.95) | 0.003 |
| all tasks (gold failures included) | 300 | 0.65 (0.54–0.78) | 0.93 (0.80–1.07) | 0.81 (0.70–0.95) | 0.0007 |
| leave one repository out (10 fits, min–max) |  | 0.63 (0.61–0.65) | 0.96 (0.94–0.99) | 0.78 (0.72–0.80) | 0.001 |

*Also as CSV: [`robustness.csv`](robustness.csv).*

### Table 2. Raw numbers

The same values unformatted.

**How to read it:** For further use.

| variant | tasks | interaction p | mini OR | mini lo | mini hi | ami OR | ami lo | ami hi | tianxi OR | tianxi lo | tianxi hi |
|---|---|---|---|---|---|---|---|---|---|---|---|
| main: gold-passing tasks | 274 | 0.0004 | 0.63 | 0.52 | 0.76 | 0.96 | 0.81 | 1.13 | 0.78 | 0.64 | 0.94 |
| without conan and cfn-lint | 219 | 0 | 0.6 | 0.47 | 0.75 | 0.92 | 0.77 | 1.1 | 0.75 | 0.59 | 0.95 |
| all tasks (gold failures included) | 300 | 0.0007 | 0.65 | 0.54 | 0.78 | 0.93 | 0.8 | 1.07 | 0.81 | 0.7 | 0.95 |
| leave one repository out (10 fits, min–max) |  | 0 | 0.63 | 0.61 | 0.65 | 0.96 | 0.94 | 0.99 | 0.78 | 0.72 | 0.8 |

*Also as CSV: [`raw.csv`](raw.csv).*

## References

- Cameron, A. C. & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference. Journal of Human Resources 50(2), 317–372.

