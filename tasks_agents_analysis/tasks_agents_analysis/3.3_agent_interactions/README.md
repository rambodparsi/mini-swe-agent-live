# 3.3 Agent × feature interactions (pooled model)

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** The fix-size effect differs between agents (Wald p = 0.0004): predicted success for a 500-line fix is 8% for mini-SWE-agent vs 53% (ami-agent) and 60% (TianxiCode).

## Question

Does a property hurt one agent more than another? In particular, is mini-SWE-agent more sensitive to fix size than the others, beyond being weaker overall?

## Why this analysis

3.2 fits each agent separately; a pooled model tests directly whether the slopes differ. This turns "mini is worse" into the more useful "mini is especially hurt by large fixes", which points to a mechanism (3.6).

## Data and method

- All three agents pooled: resolved ~ agent × (log₂ fix lines + clarity ≥ 1 + ≥ 2 files) + log₂ F2P tests;
  logistic regression with repository-clustered standard errors.
- Wald test that the agent × feature interaction terms are all zero (= same slope for every agent), per feature.
- Predicted success vs fix size per agent, other terms at their sample means.

## Figures

### Figure 1. Predicted success vs fix size

![Predicted success vs fix size](interaction.png)

Lines = model prediction per agent, band = 95% CI; points = observed success in fix-size quartiles (at the quartile's median size). The Wald test of the interaction is printed.

**How to read it:** Steeper lines are agents more hurt by large fixes; lines that diverge to the right are an interaction.

## Result

- **The fix-size slope differs between agents** (Wald χ²(2) = 15.8, p = 0.0004).
  Predicted success at 1 / 10 / 100 / 500 changed lines: mini-SWE-agent 88 / 58 /
  21 / 8%, ami-agent 76 / 68 / 60 / 53%,
  TianxiCode 89 / 81 / 70 / 60%.
- The multi-file slope also differs (χ²(2) = 16.7, p = 0.0002): this is
  ami-agent's weakness (3.2).
- The clarity slope does not differ (χ²(2) = 1.0, p = 0.6).

## Tables

### Table 1. Interaction tests

Wald χ² and p for "the feature's effect is the same for all agents".

**How to read it:** p < 0.05 means the feature affects the agents differently.

| interaction | chi2 | df | p |
|---|---|---|---|
| agent × log2_lines | 15.77 | 2 | 0.000376 |
| agent × unclear | 1.04 | 2 | 0.59 |
| agent × multi_file | 16.66 | 2 | 0.000241 |

*Also as CSV: [`interaction_tests.csv`](interaction_tests.csv).*

### Table 2. Pooled model coefficients

Log-odds coefficients, standard errors, z and p of every term (mini-SWE-agent is the reference agent).

**How to read it:** `agent_c[T.ami]:log2_lines` is how much less negative ami-agent's size slope is than mini-SWE-agent's.

| term | coef | se | z | p |
|---|---|---|---|---|
| Intercept | 2.41 | 0.36 | 6.72 | 0 |
| agent_c[T.ami] | -0.5 | 0.47 | -1.08 | 0.28 |
| agent_c[T.tianxi] | -0.52 | 1.02 | -0.51 | 0.61 |
| log2_lines | -0.5 | 0.09 | -5.4 | 0 |
| agent_c[T.ami]:log2_lines | 0.38 | 0.1 | 3.95 | 0.0001 |
| agent_c[T.tianxi]:log2_lines | 0.32 | 0.13 | 2.38 | 0.02 |
| unclear | -0.34 | 0.35 | -0.98 | 0.33 |
| agent_c[T.ami]:unclear | 0.37 | 0.38 | 0.97 | 0.33 |
| agent_c[T.tianxi]:unclear | 0.36 | 0.47 | 0.76 | 0.45 |
| multi_file | 0.06 | 0.3 | 0.19 | 0.85 |
| agent_c[T.ami]:multi_file | -0.95 | 0.36 | -2.61 | 0.01 |
| agent_c[T.tianxi]:multi_file | 0.58 | 0.52 | 1.1 | 0.27 |
| log2_f2p | -0.2 | 0.06 | -3.14 | 0 |

*Also as CSV: [`coefficients.csv`](coefficients.csv).*

## References

- Cameron, A. C. & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference. Journal of Human Resources 50(2), 317–372.

