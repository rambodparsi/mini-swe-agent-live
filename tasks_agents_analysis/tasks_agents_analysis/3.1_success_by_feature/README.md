# 3.1 Success by each task feature

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Fix size matters for every agent (mini-SWE-agent falls from 72% to 18% from the smallest to the largest quartile); clarity matters only for mini-SWE-agent.

## Question

Taken one at a time, which task properties go with success, and for which agent?

## Why this analysis

The simplest, most transparent view of the data: success rate per bin of each feature, per agent. It shows the raw patterns that the models of 3.2–3.3 then disentangle (several features overlap, 1.7).

## Data and method

- 274 gold-passing tasks × 3 agents.
- Eight features binned: fix-size quartiles (Q1 1–9, Q2 10–24, Q3 24–63, Q4
  64–1313 lines), fix files, clarity, description quality, file location, solution in the issue, task
  type, F2P tests (labels from 1.5).
- Per agent and feature: χ² test of independence between bin and success (Fisher's exact test for 2 × 2 tables).

## Figures

### Figure 1. Resolved share per bin of each feature

![Resolved share per bin of each feature](success_by_feature.png)

One panel per feature; points = % resolved in the bin, per agent; the number under each bin is its task count; marks under each title = significance per agent in legend order. Bins: description quality repro = reproducible example, text = partial example or text enough, too little = not enough information; file location named = named exactly or in a stack trace, keyword = only keywords; solution full = complete in words or exact patch, part = partial, wrong = misleading.

**How to read it:** A line that falls from left to right is a feature that hurts that agent; flat lines mean no relation. Bins with few tasks (n < 20) are noisy.

## Result

- **Fix size:** resolved share from the smallest to the largest quartile — mini-SWE-agent 72% →
  18%, ami-agent 78% → 49%, TianxiCode 86% → 65%.
- **Clarity** (0 → 2–3): mini-SWE-agent 55% → 18%, ami-agent
  67% → 53%, TianxiCode 77% → 82%.
- **F2P tests** (1 → 4+): mini-SWE-agent 63% → 28%, ami-agent 77% →
  42%, TianxiCode 75% → 76%.
- Significant features (p < 0.05): mini-SWE-agent: Fix size (lines, quartile), Fix files, Clarity (0 = clear), Solution in issue, F2P tests; ami-agent: Fix size (lines, quartile), Fix files, Solution in issue, F2P tests; TianxiCode: Fix size (lines, quartile), Fix files, File location in issue.
- Size and clarity overlap (1.7), so the clarity pattern for mini-SWE-agent may be partly size; 3.2 separates them.

## Tables

### Table 1. Resolved share per feature bin and agent

For each feature and bin, the number of tasks and the percentage each agent resolves.

**How to read it:** Compare agents within a row, and bins within a feature.

| feature | bin | tasks | mini-SWE-agent | ami-agent | TianxiCode |
|---|---|---|---|---|---|
| Fix size (lines, quartile) | Q1 | 69 | 72.5 | 78.3 | 85.5 |
| Fix size (lines, quartile) | Q2 | 73 | 58.9 | 67.1 | 76.7 |
| Fix size (lines, quartile) | Q3 | 64 | 26.6 | 59.4 | 76.6 |
| Fix size (lines, quartile) | Q4 | 68 | 17.6 | 48.5 | 64.7 |
| Fix files | 1 | 108 | 58.3 | 79.6 | 75 |
| Fix files | 2–3 | 109 | 45.9 | 59.6 | 83.5 |
| Fix files | 4+ | 57 | 15.8 | 40.4 | 63.2 |
| Clarity (0 = clear) | 1 | 158 | 41.1 | 62.7 | 74.7 |
| Clarity (0 = clear) | 2–3 | 17 | 17.6 | 52.9 | 82.4 |
| Clarity (0 = clear) | 0 | 99 | 54.5 | 66.7 | 76.8 |
| Description quality | repro | 144 | 45.1 | 66.7 | 73.6 |
| Description quality | text | 121 | 44.6 | 60.3 | 76.9 |
| Description quality | too little | 9 | 33.3 | 55.6 | 100 |
| File location in issue | named | 63 | 50.8 | 63.5 | 85.7 |
| File location in issue | keyword | 193 | 44 | 62.7 | 71 |
| File location in issue | none | 18 | 27.8 | 72.2 | 94.4 |
| Solution in issue | none | 126 | 47.6 | 67.5 | 74.6 |
| Solution in issue | full | 42 | 64.3 | 73.8 | 88.1 |
| Solution in issue | part | 97 | 36.1 | 56.7 | 73.2 |
| Solution in issue | wrong | 9 | 0 | 33.3 | 66.7 |
| Task type | bug | 182 | 48.4 | 64.3 | 77.5 |
| Task type | feature | 83 | 36.1 | 59 | 72.3 |
| Task type | other | 9 | 44.4 | 88.9 | 77.8 |
| F2P tests | 1 | 129 | 62.8 | 76.7 | 75.2 |
| F2P tests | 2–3 | 69 | 29 | 62.3 | 76.8 |
| F2P tests | 4+ | 76 | 27.6 | 42.1 | 76.3 |

*Also as CSV: [`success_rates.csv`](success_rates.csv).*

### Table 2. Tests of independence

p-value of the χ² (or Fisher) test between the feature's bins and success, per agent.

**How to read it:** p < 0.05 means success differs between the bins of that feature for that agent.

| feature | mini-SWE-agent | ami-agent | TianxiCode |
|---|---|---|---|
| Clarity (0 = clear) | 0.01 | 0.52 | 0.76 |
| Description quality | 0.79 | 0.5 | 0.19 |
| F2P tests | 6.99e-08 | 4.09e-06 | 0.96 |
| File location in issue | 0.22 | 0.72 | 0.01 |
| Fix files | 1.08e-06 | 2.25e-06 | 0.01 |
| Fix size (lines, quartile) | 3.88e-12 | 0 | 0.04 |
| Solution in issue | 0.000658 | 0.04 | 0.23 |
| Task type | 0.18 | 0.2 | 0.65 |

*Also as CSV: [`p_values.csv`](p_values.csv).*

