# 2.9 Termination reasons

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** All 300 mini-SWE-agent runs end by submitting; the longest used 39 of 100 calls and the most expensive $0.425 of $2: it stops by choice.

## Question

Does mini-SWE-agent stop because it decides it is done, or because it hits its step or cost limit? How do the other agents' runs end?

## Why this analysis

mini-SWE-agent runs short (2.7). If it were cut off by its limits, raising them would help; if it stops by itself, its weakness is deciding too early that a fix is complete, which is what Level 3 (3.6, 3.9) shows.

## Data and method

- mini-SWE-agent: `info.exit_status` of every trajectory; model calls and cost against the configured limits
  (step_limit 100, cost_limit $2 in `minilab/configs/swelive.yaml`).
- ami-agent: `exitReason`; TianxiCode: `status` / `timed_out` in `meta.json`.

## Figures

### Figure 1. mini-SWE-agent's usage against its limits

![mini-SWE-agent's usage against its limits](termination.png)

(a) Model calls per run with the step limit (dashed). (b) Cost per run with the cost limit (dashed).

**How to read it:** Bars far to the left of the dashed lines mean the limits never bind.

## Result

- **All 300 of 300 mini-SWE-agent runs end with `Submitted`**: the agent ran its own submit
  command every time.
- Its longest run used **39 of 100 calls** (95th percentile 19.0), and
  its most expensive run cost **$0.425 of $2** (95th percentile $0.161).
  The limits never bind: mini-SWE-agent stops because it decides it is done.
- Other agents: ami-agent completed 225, error 1, max_turns 64, no trajectory 10; TianxiCode ok 300.

## Tables

### Table 1. How the runs ended

Number of runs per exit reason and agent.

**How to read it:** `Submitted` (mini) = the agent ran its own submit command; `max_turns` (ami) = it ran out of turns.

| agent | Submitted | completed | error | max turns | no trajectory | ok |
|---|---|---|---|---|---|---|
| mini-SWE-agent | 300 | 0 | 0 | 0 | 0 | 0 |
| ami-agent | 0 | 225 | 1 | 64 | 10 | 0 |
| TianxiCode | 0 | 0 | 0 | 0 | 0 | 300 |

*Also as CSV: [`exit_reasons.csv`](exit_reasons.csv).*

### Table 2. mini-SWE-agent's usage vs limits

Median, 95th percentile and maximum of calls and cost, next to the configured limits.

**How to read it:** Even the maximum is far below the limit.

| measure | limit | median | p95 | max |
|---|---|---|---|---|
| model calls | 100 | 11 | 19 | 39 |
| cost (USD) | 2 | 0.07 | 0.16 | 0.42 |

*Also as CSV: [`mini_usage_vs_limits.csv`](mini_usage_vs_limits.csv).*

