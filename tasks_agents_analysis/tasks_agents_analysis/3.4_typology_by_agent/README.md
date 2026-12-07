# 3.4 Task typology × agent

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** On small fixes all agents score 60–81%; on large fixes mini-SWE-agent drops to 20–27% while the others hold up.

## Question

Which of the four kinds of task (1.11: well/under-specified × small/large fix) does each agent handle?

## Why this analysis

The most readable summary of Level 3: one table that says where each agent works and where it breaks, in the vocabulary of the task typology.

## Data and method

- Gold-passing tasks in the four kinds of 1.11 (clarity 0 vs ≥ 1; gold fix ≤ vs > median lines).
- Resolved share per kind and agent.

## Figures

### Figure 1. Resolved share per kind of task

![Resolved share per kind of task](typology_agents.png)

Cell = % of the kind's tasks the agent resolves; n = tasks in the kind.

**How to read it:** Compare the top two rows (small fixes) with the bottom two (large fixes) within each column.

## Result

- **well specified / small fix** (69 tasks): mini-SWE-agent 67%, ami-agent 70%, TianxiCode 81%.
- **under-specified / small fix** (81 tasks): mini-SWE-agent 60%, ami-agent 72%, TianxiCode 78%.
- **well specified / large fix** (30 tasks): mini-SWE-agent 27%, ami-agent 60%, TianxiCode 67%.
- **under-specified / large fix** (94 tasks): mini-SWE-agent 20%, ami-agent 53%, TianxiCode 73%.
- Specification changes success by at most 7 points within any agent and size; size
  changes it by up to 47 points
  (mini-SWE-agent).

## Tables

### Table 1. Resolved share per kind of task

The numbers behind the figure.

**How to read it:** Rows differing only in specification show the clarity effect; rows differing only in size show the size effect.

| kind of task | mini-SWE-agent | ami-agent | TianxiCode | tasks |
|---|---|---|---|---|
| well specified / small fix | 66.7 | 69.6 | 81.2 | 69 |
| under-specified / small fix | 60.5 | 71.6 | 77.8 | 81 |
| well specified / large fix | 26.7 | 60 | 66.7 | 30 |
| under-specified / large fix | 20.2 | 53.2 | 73.4 | 94 |

*Also as CSV: [`typology.csv`](typology.csv).*

