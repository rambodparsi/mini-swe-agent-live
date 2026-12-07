# 2.12 Our mini-SWE-agent run vs leaderboard entries

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Our mini-SWE-agent run (41.0%) sits 21–30 points below the four leaderboard entries.

## Question

Where does our mini-SWE-agent run sit among published SWE-bench-Live lite submissions?

## Why this analysis

A sanity check of our setup: a run far outside the published range would point to a configuration or environment problem. It also frames what part of the gap may come from protocol differences (hints, test names, evaluation environment) rather than agent skill.

## Data and method

- The four lite submissions copied into `patch_diff/mini-swe-agent_vs_leaderboards_preds_and_trajs/`
  (SWE-bench-Live/submission, commit 501f80d, MIT licence) and our run.
- Resolved share on all tasks with 95% Wilson intervals, and on gold-passing tasks.

## Figures

### Figure 1. Resolve rates of leaderboard entries and our run

![Resolve rates of leaderboard entries and our run](leaderboard.png)

Filled point = all tasks with 95% Wilson interval; hollow point = gold-passing tasks.

**How to read it:** Entries whose intervals overlap are not clearly different.

## Result

- **mini-swe-agent (ours):** 123 resolved, 41.0% (35.6–46.6).
- **agav_gpt-5.5:** 186 resolved, 62.0% (56.4–67.3), 29 empty patches.
- **ami-agent:** 189 resolved, 63.0% (57.4–68.3), 9 empty patches.
- **sapient-slingshot-agent_v3.4.0_gpt-5.6-sol:** 211 resolved, 70.3% (64.9–75.2).
- **tianxicode_deepseek-flash:** 213 resolved, 71.0% (65.6–75.8).
- Our run is 21–30 points below the other entries. Part of this gap is protocol (see the
  caveats in the top-level README), not only the agent.

## Tables

### Table 1. Leaderboard entries

Resolved tasks, rate with interval, rate on gold-passing tasks and empty patches per entry.

**How to read it:** Entries are sorted from lowest to highest rate.

| entry | resolved | rate pct | ci low pct | ci high pct | rate gold passing pct | empty |
|---|---|---|---|---|---|---|
| mini-swe-agent (ours) | 123 | 41 | 35.6 | 46.6 | 44.5 | 0 |
| agav_gpt-5.5 | 186 | 62 | 56.4 | 67.3 | 65 | 29 |
| ami-agent | 189 | 63 | 57.4 | 68.3 | 63.5 | 9 |
| sapient-slingshot-agent_v3.4.0_gpt-5.6-sol | 211 | 70.3 | 64.9 | 75.2 | 73.7 | 0 |
| tianxicode_deepseek-flash | 213 | 71 | 65.6 | 75.8 | 75.9 | 0 |

*Also as CSV: [`leaderboard.csv`](leaderboard.csv).*

## References

- Zhang, L. et al. (2025). SWE-bench Goes Live! NeurIPS 2025 Datasets & Benchmarks. arXiv:2505.23419.
- Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. JASA 22(158), 209–212.

