# 2.1 Resolve rates with confidence intervals

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** mini-SWE-agent 44.5%, ami-agent 63.5%, TianxiCode 75.9% of the 274 gold-passing tasks; the intervals do not overlap between mini-SWE-agent and the other two.

## Question

How many tasks does each agent resolve, on all 300 tasks and on the 274 tasks whose gold patch passes on our server, and how precise are these rates?

## Why this analysis

This is the headline result of the benchmark. With a few hundred tasks a rate is only known to about ±6 points, so each rate needs an interval before two agents are called different (the paired test is 2.3).

## Data and method

- Resolved = the task id is in the agent's `success_ids`/`resolved_ids` in `agent_runs/<agent>/results/results.json`
  (SWE-bench-Live evaluator: every F2P test passes and no P2P test fails).
- mini-SWE-agent: our run, evaluated on our server; ami-agent and TianxiCode: their leaderboard results.
- Rates on all tasks and on the gold-passing tasks (1.10), with 95% Wilson score intervals (Wilson 1927).

## Figures

### Figure 1. Share of tasks resolved per agent

![Share of tasks resolved per agent](resolve_rates.png)

Light bars = all 300 tasks, dark bars = 274 gold-passing tasks; error bars = 95% Wilson intervals; printed: rate and resolved/total.

**How to read it:** Two agents differ clearly when their error bars do not overlap; the title orders the agents by rate on gold-passing tasks.

## Result

- **mini-SWE-agent:** 123/300 = 41.0%
  (35.6–46.6) on all tasks;
  122/274 = **44.5%**
  (38.8–50.4) on gold-passing tasks.
- **ami-agent:** 189/300 = 63.0%
  (57.4–68.3) on all tasks;
  174/274 = **63.5%**
  (57.7–69.0) on gold-passing tasks.
- **TianxiCode:** 213/300 = 71.0%
  (65.6–75.8) on all tasks;
  208/274 = **75.9%**
  (70.5–80.6) on gold-passing tasks.
- Leaving out the gold-failing tasks helps mini-SWE-agent most, because those tasks fail in its environment;
  the leaderboard agents were evaluated elsewhere (1.10).

## Tables

### Table 1. Resolve rates

Resolved tasks, rate and 95% Wilson interval per agent, on all tasks and on gold-passing tasks.

**How to read it:** The gold-passing rate is the fairer comparison for mini-SWE-agent, whose environment was ours.

| agent | model | tasks | resolved | n | rate pct | ci low pct | ci high pct |
|---|---|---|---|---|---|---|---|
| mini-SWE-agent | GPT-6.1-sol | all tasks | 123 | 300 | 41 | 35.6 | 46.6 |
| mini-SWE-agent | GPT-6.1-sol | gold-passing tasks | 122 | 274 | 44.5 | 38.8 | 50.4 |
| ami-agent | Claude Opus 4.6 | all tasks | 189 | 300 | 63 | 57.4 | 68.3 |
| ami-agent | Claude Opus 4.6 | gold-passing tasks | 174 | 274 | 63.5 | 57.7 | 69 |
| TianxiCode | DeepSeek-Flash | all tasks | 213 | 300 | 71 | 65.6 | 75.8 |
| TianxiCode | DeepSeek-Flash | gold-passing tasks | 208 | 274 | 75.9 | 70.5 | 80.6 |

*Also as CSV: [`rates.csv`](rates.csv).*

## References

- Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. JASA 22(158), 209–212.
- Zhang, L. et al. (2025). SWE-bench Goes Live! NeurIPS 2025 Datasets & Benchmarks. arXiv:2505.23419.

