# 2.3 Pairwise McNemar tests

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** All three pairwise differences are significant on the same tasks (mini-SWE-agent vs ami-agent p = 3e-07; mini-SWE-agent vs TianxiCode p = 7e-14; ami-agent vs TianxiCode p = 0.003).

## Question

Are the differences between agents real, given that every agent ran exactly the same tasks?

## Why this analysis

Comparing two independent rates (2.1) ignores the pairing. On paired data only the discordant tasks (solved by one agent of a pair but not the other) carry information, and McNemar's test uses exactly these; it is more powerful and the correct test here.

## Data and method

- Gold-passing tasks; for each pair of agents, a 2 × 2 table of solved / not solved.
- Exact McNemar test on the discordant counts (McNemar 1947); p-values corrected for three comparisons with
  Holm's method (Holm 1979).

## Figures

### Figure 1. Discordant tasks per pair of agents

![Discordant tasks per pair of agents](mcnemar.png)

For each pair, bars to the left = tasks only the first agent solves, to the right = tasks only the second solves; Holm-corrected p printed on the right.

**How to read it:** The longer side wins the pair; a strongly lopsided pair with a small p is a real difference.

## Result

- **mini-SWE-agent vs ami-agent:** only mini-SWE-agent 23, only ami-agent 75
  (both 99, neither 77); Holm p = 3e-07.
- **mini-SWE-agent vs TianxiCode:** only mini-SWE-agent 24, only TianxiCode 110
  (both 98, neither 42); Holm p = 7e-14.
- **ami-agent vs TianxiCode:** only ami-agent 44, only TianxiCode 78
  (both 130, neither 22); Holm p = 0.003.
- All differences in 2.1 hold on paired data.

## Tables

### Table 1. McNemar tests

For each pair, tasks solved only by A, only by B, by both and by neither, exact p and Holm-corrected p.

**How to read it:** `only_a` and `only_b` are the discordant tasks; the test asks whether they are split 50:50.

| agent a | agent b | only a | only b | both | neither | p | p holm |
|---|---|---|---|---|---|---|---|
| mini-SWE-agent | ami-agent | 23 | 75 | 99 | 77 | 1.32e-07 | 2.63e-07 |
| mini-SWE-agent | TianxiCode | 24 | 110 | 98 | 42 | 2.36e-14 | 7.08e-14 |
| ami-agent | TianxiCode | 44 | 78 | 130 | 22 | 0 | 0 |

*Also as CSV: [`tests.csv`](tests.csv).*

## References

- McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages. Psychometrika 12(2), 153–157.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics 6(2), 65–70.

