# 2.7 Effort and cost

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Median steps: mini-SWE-agent 11, ami-agent 69.5, TianxiCode 31; cost per resolved task differs by about 2,514×.

## Question

How much effort (steps, time) and money does each agent spend per task and per resolved task?

## Why this analysis

A practical comparison (cost matters as much as accuracy in deployment), and the basis for the effort-scaling analysis (3.6), which explains mini-SWE-agent's failures on large fixes.

## Data and method

- Steps as each agent counts them: mini-SWE-agent = model calls (`info.model_stats.api_calls`), ami-agent = turns,
  TianxiCode = `steps` in `meta.json`. These units differ, so compare shapes, not absolute numbers.
- Cost: mini-SWE-agent's litellm cost, ami-agent's own `usage.estimatedCost`, TianxiCode's `cost` in `meta.json`.
- Cost per resolved task = total cost ÷ resolved tasks (all tasks).

## Figures

### Figure 1. Steps per task and cost per resolved task

![Steps per task and cost per resolved task](effort.png)

(a) Steps per task (log scale), thick tick = median; dashed = mini-SWE-agent's step limit. (b) Cost per resolved task (log scale).

**How to read it:** In (a), mini-SWE-agent's cloud sits far below its limit, so it is not being cut off. In (b), each gridline is ten times more expensive.

## Result

- **mini-SWE-agent:** median 11 steps (max 39), median
  2.9 min, median $0.066 per task,
  total $23.75, **$0.193 per resolved task**.
- **ami-agent:** median 69.5 steps (max 140), median
  13.4 min, median $31.236 per task,
  total $12,939.67, **$68.464 per resolved task**.
- **TianxiCode:** median 31 steps (max 131), median
  3.7 min, median $0.015 per task,
  total $5.80, **$0.027 per resolved task**.
- mini-SWE-agent uses about a tenth of its 100-step budget; why it stops is the subject of 2.9.

## Tables

### Table 1. Effort and cost per agent

Steps, wall time and cost per task, total cost and cost per resolved task.

**How to read it:** ami-agent's cost is its own estimate and has no trajectory for some tasks.

| agent | runs with a trajectory | median steps | max steps | median wall time (min) | median cost (USD) | total cost (USD) | resolved | cost per resolved task (USD) |
|---|---|---|---|---|---|---|---|---|
| mini-SWE-agent | 300 | 11 | 39 | 2.87 | 0.07 | 23.75 | 123 | 0.19 |
| ami-agent | 290 | 69.5 | 140 | 13.44 | 31.24 | 12,939.67 | 189 | 68.46 |
| TianxiCode | 300 | 31 | 131 | 3.68 | 0.01 | 5.8 | 213 | 0.03 |

*Also as CSV: [`effort_cost.csv`](effort_cost.csv).*

