# 2.8 Effort vs outcome

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Failed runs are longer for every agent (median steps resolved vs failed: mini-SWE-agent 10 vs 12; ami-agent 65.5 vs 80.5; TianxiCode 30 vs 36).

## Question

Do failed runs take more steps than successful ones, within each agent?

## Why this analysis

If failures are longer, run length is a cheap warning signal during a run (e.g. to stop or retry). If they are not, an agent fails without "noticing" the task is hard, which matters for mini-SWE-agent's early stopping.

## Data and method

- All runs with a step count; steps of resolved vs not-resolved runs within each agent.
- Two-sided Mann–Whitney U test per agent (Mann & Whitney 1947).

## Figures

### Figure 1. Steps of resolved and failed runs

![Steps of resolved and failed runs](effort_vs_outcome.png)

Jittered points per run (log scale), thick tick and printed value = median; p = Mann–Whitney U per agent.

**How to read it:** Compare the two ticks within one colour; do not compare heights across colours (different step units).

## Result

- **mini-SWE-agent:** median 10 steps when resolved vs 12 when
  not (p = 1e-06).
- **ami-agent:** median 65.5 steps when resolved vs 80.5 when
  not (p = 0.02).
- **TianxiCode:** median 30 steps when resolved vs 36 when
  not (p = 0.03).
- The difference is small for mini-SWE-agent in absolute terms: it fails on hard tasks without working much
  longer on them (3.6).

## Tables

### Table 1. Steps by outcome

Median steps of resolved and not-resolved runs, run counts and Mann–Whitney p per agent.

**How to read it:** A higher median for "not resolved" means failures take longer.

| agent | median steps resolved | median steps not resolved | runs resolved | runs not resolved | mann whitney p |
|---|---|---|---|---|---|
| mini-SWE-agent | 10 | 12 | 123 | 177 | 1.46e-06 |
| ami-agent | 65.5 | 80.5 | 184 | 106 | 0.02 |
| TianxiCode | 30 | 36 | 213 | 87 | 0.03 |

*Also as CSV: [`steps_by_outcome.csv`](steps_by_outcome.csv).*

## References

- Mann, H. B. & Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger than the other. Annals of Mathematical Statistics 18(1), 50–60.

