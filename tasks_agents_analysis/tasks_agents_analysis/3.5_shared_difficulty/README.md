# 3.5 Shared difficulty

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Tasks nobody solves need a median 92-line fix vs 10 lines for tasks everyone solves; a solution in the issue makes a task easier for all (OR 3.07).

## Question

What makes a task hard for every agent, as opposed to hard for one agent only?

## Why this analysis

Separates general difficulty (a property of the task) from agent-specific weaknesses. The number of agents that solve a task is a simple difficulty score that does not depend on any one agent.

## Data and method

- Gold-passing tasks grouped by how many of the 3 agents solve them (0–3).
- Feature profile per group.
- Proportional-odds (ordinal logistic) regression of the number of solving agents on the seven features of 3.2
  (McCullagh 1980).

## Figures

### Figure 1. Fix size by number of solving agents, and the ordinal model

![Fix size by number of solving agents, and the ordinal model](shared_difficulty.png)

(a) Gold fix size per task (log scale) by number of agents that solve it; thick tick and printed value = median. (b) Odds ratios of the ordinal model with 95% CIs; filled = p < 0.05.

**How to read it:** In (a), medians falling from left to right mean harder tasks have bigger fixes. In (b), OR > 1 makes a task solved by more agents.

## Result

- **Solved by 0 agents:** 17 tasks, median fix 92 lines,
  82% multi-file, median 5 F2P tests,
  6% with a solution in the issue.
- **Solved by 1 agent:** 90 tasks, median fix 43 lines,
  76% multi-file, median 2 F2P tests,
  10% with a solution in the issue.
- **Solved by 2 agents:** 87 tasks, median fix 20 lines,
  53% multi-file, median 2 F2P tests,
  12% with a solution in the issue.
- **Solved by 3 agents:** 80 tasks, median fix 10 lines,
  48% multi-file, median 1 F2P tests,
  28% with a solution in the issue.
- Ordinal model: more agents solve a task when the fix is smaller (OR 0.73 per doubling,
  p = 9.5e-06), it has fewer F2P tests (0.76, p = 0.0026) and **its issue
  already contains the solution (3.07, 1.51–6.25)**. Clarity has no effect
  (0.98, p = 0.93).

## Tables

### Table 1. Profile of tasks by number of solving agents

Tasks, median fix lines, % multi-file, % clarity ≥ 1, median F2P, % feature requests, % with a complete solution in the issue.

**How to read it:** Read down a column to see how a feature changes from hardest (0) to easiest (3) tasks.

| agents solving | tasks | median fix lines | multi file pct | unclear pct | median f2p | feature pct | solution in issue pct |
|---|---|---|---|---|---|---|---|
| 0 | 17 | 92 | 82.4 | 58.8 | 5 | 41.2 | 5.9 |
| 1 | 90 | 43 | 75.6 | 68.9 | 2 | 35.6 | 10 |
| 2 | 87 | 20 | 52.9 | 72.4 | 2 | 28.7 | 11.5 |
| 3 | 80 | 10 | 47.5 | 50 | 1 | 23.8 | 27.5 |

*Also as CSV: [`profile_by_agents_solving.csv`](profile_by_agents_solving.csv).*

### Table 2. Ordinal model

Odds ratio, 95% CI and p of each feature for being solved by more agents.

**How to read it:** OR < 1 makes a task harder for all agents.

| term | OR | lo | hi | p |
|---|---|---|---|---|
| fix lines (×2) | 0.73 | 0.64 | 0.84 | 0 |
| ≥ 2 files | 0.71 | 0.42 | 1.21 | 0.21 |
| F2P tests (×2) | 0.76 | 0.64 | 0.91 | 0 |
| clarity ≥ 1 | 0.98 | 0.59 | 1.62 | 0.93 |
| file named / in trace | 1.23 | 0.69 | 2.21 | 0.48 |
| solution in issue | 3.07 | 1.51 | 6.25 | 0 |
| feature request | 0.76 | 0.44 | 1.31 | 0.33 |

*Also as CSV: [`ordinal_model.csv`](ordinal_model.csv).*

### Table 3. Tasks no agent solves

The gold-passing tasks none of the three agents resolves, largest fix first.

**How to read it:** Open the links to study the hardest tasks of the benchmark.

| instance id | repo | gold lines | gold files | fail to pass | clarity | task type |
|---|---|---|---|---|---|---|
| [reflex-dev__reflex-4711](https://github.com/reflex-dev/reflex/pull/4711) | reflex-dev/reflex | 1313 | 7 | 18 | 1 | feature_request |
| [pydata__xarray-9636](https://github.com/pydata/xarray/pull/9636) | pydata/xarray | 1131 | 13 | 10 | 0 | bug_fix |
| [instructlab__instructlab-2592](https://github.com/instructlab/instructlab/pull/2592) | instructlab/instructlab | 403 | 17 | 5 | 1 | feature_request |
| [tox-dev__tox-3388](https://github.com/tox-dev/tox/pull/3388) | tox-dev/tox | 332 | 19 | 5 | 0 | bug_fix |
| [instructlab__instructlab-2572](https://github.com/instructlab/instructlab/pull/2572) | instructlab/instructlab | 274 | 2 | 3 | 3 | feature_request |
| [conan-io__conan-17538](https://github.com/conan-io/conan/pull/17538) | conan-io/conan | 170 | 6 | 7 | 1 | feature_request |
| [reflex-dev__reflex-4720](https://github.com/reflex-dev/reflex/pull/4720) | reflex-dev/reflex | 161 | 6 | 8 | 1 | bug_fix |
| [instructlab__instructlab-2825](https://github.com/instructlab/instructlab/pull/2825) | instructlab/instructlab | 126 | 15 | 1 | 0 | feature_request |
| [stanford-crfm__helm-3467](https://github.com/stanford-crfm/helm/pull/3467) | stanford-crfm/helm | 92 | 5 | 1 | 1 | bug_fix |
| [kedro-org__kedro-4580](https://github.com/kedro-org/kedro/pull/4580) | kedro-org/kedro | 68 | 3 | 8 | 0 | bug_fix |
| [run-llama__llama_deploy-458](https://github.com/run-llama/llama_deploy/pull/458) | run-llama/llama_deploy | 60 | 9 | 13 | 1 | bug_fix |
| [wemake-services__wemake-python-styleguide-3128](https://github.com/wemake-services/wemake-python-styleguide/pull/3128) | wemake-services/wemake-python-styleguide | 53 | 4 | 58 | 1 | feature_request |
| [privacyidea__privacyidea-4251](https://github.com/privacyidea/privacyidea/pull/4251) | privacyidea/privacyidea | 44 | 2 | 1 | 1 | bug_fix |
| [joke2k__faker-2142](https://github.com/joke2k/faker/pull/2142) | joke2k/faker | 30 | 1 | 2 | 1 | bug_fix |
| [aws-cloudformation__cfn-lint-3798](https://github.com/aws-cloudformation/cfn-lint/pull/3798) | aws-cloudformation/cfn-lint | 26 | 2 | 26 | 0 | feature_request |
| [matplotlib__matplotlib-29781](https://github.com/matplotlib/matplotlib/pull/29781) | matplotlib/matplotlib | 17 | 1 | 1 | 0 | bug_fix |
| [aws-cloudformation__cfn-lint-3866](https://github.com/aws-cloudformation/cfn-lint/pull/3866) | aws-cloudformation/cfn-lint | 5 | 1 | 1 | 0 | bug_fix |

*Also as CSV: [`solved_by_none.csv`](solved_by_none.csv).*

## References

- McCullagh, P. (1980). Regression models for ordinal data. JRSS B 42(2), 109–142.

