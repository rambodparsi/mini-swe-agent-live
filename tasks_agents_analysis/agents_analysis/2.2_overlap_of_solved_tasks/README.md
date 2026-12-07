# 2.2 Overlap of solved tasks

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** 80 tasks are solved by all three agents and 257/274 (94%) by at least one; 17 are solved by none.

## Question

Do the agents solve the same tasks? Which tasks only one agent solves, and how many tasks would a combination of the three ("oracle") solve?

## Why this analysis

If the agents solved nested sets of tasks, difficulty would be one shared scale; if each solves tasks the others miss, they have different strengths, which Level 3 explains. The oracle is the ceiling for running several agents and picking a working patch.

## Data and method

- 274 gold-passing tasks; each task is assigned to the exact set of agents that resolved it.
- Counts per exact set in an UpSet layout (Lex et al. 2014); oracle = tasks resolved by at least one agent.

## Figures

### Figure 1. Tasks per exact set of solving agents

![Tasks per exact set of solving agents](overlap.png)

Top = number of tasks in each exact combination; bottom = coloured dots mark the agents in the combination.

**How to read it:** Read each column as "solved by exactly these agents". Single coloured dots are tasks only that agent solves; the grey bar on the right is tasks nobody solves.

## Result

- **80 tasks are solved by all three agents; 257 of 274 (94%) by at least one;
  17 by none.**
- Only one agent solves: TianxiCode 60, ami-agent 25, mini-SWE-agent 5.
  mini-SWE-agent adds almost nothing the others miss.
- The oracle solves 49 more tasks than the best single agent (TianxiCode, 208): the agents are
  partly complementary.

## Tables

### Table 1. Tasks per combination of solving agents

Number and share of tasks solved by exactly each combination, with one example task.

**How to read it:** The rows add up to the 274 gold-passing tasks.

| solved by | agents | tasks | share pct | example |
|---|---|---|---|---|
| mini-SWE-agent + ami-agent + TianxiCode | 3 | 80 | 29.2 | amoffat__sh-744 |
| TianxiCode | 1 | 60 | 21.9 | aiogram__aiogram-1594 |
| ami-agent + TianxiCode | 2 | 50 | 18.2 | beetbox__beets-5457 |
| ami-agent | 1 | 25 | 9.1 | aws-cloudformation__cfn-lint-3764 |
| mini-SWE-agent + ami-agent | 2 | 19 | 6.9 | aws-cloudformation__cfn-lint-3767 |
| mini-SWE-agent + TianxiCode | 2 | 18 | 6.6 | conan-io__conan-17967 |
| mini-SWE-agent | 1 | 5 | 1.8 | aws-cloudformation__cfn-lint-3855 |
| none | 0 | 17 | 6.2 | aws-cloudformation__cfn-lint-3798 |

*Also as CSV: [`combinations.csv`](combinations.csv).*

### Table 2. Tasks no agent solves

Every gold-passing task that none of the three agents resolves, with its fix size, F2P tests and clarity.

**How to read it:** These are the hardest tasks of the benchmark; 3.5 explains what they have in common.

| instance id | repo | gold lines | gold files | fail to pass | clarity |
|---|---|---|---|---|---|
| [aws-cloudformation__cfn-lint-3798](https://github.com/aws-cloudformation/cfn-lint/pull/3798) | aws-cloudformation/cfn-lint | 26 | 2 | 26 | 0 |
| [aws-cloudformation__cfn-lint-3866](https://github.com/aws-cloudformation/cfn-lint/pull/3866) | aws-cloudformation/cfn-lint | 5 | 1 | 1 | 0 |
| [conan-io__conan-17538](https://github.com/conan-io/conan/pull/17538) | conan-io/conan | 170 | 6 | 7 | 1 |
| [instructlab__instructlab-2572](https://github.com/instructlab/instructlab/pull/2572) | instructlab/instructlab | 274 | 2 | 3 | 3 |
| [instructlab__instructlab-2592](https://github.com/instructlab/instructlab/pull/2592) | instructlab/instructlab | 403 | 17 | 5 | 1 |
| [instructlab__instructlab-2825](https://github.com/instructlab/instructlab/pull/2825) | instructlab/instructlab | 126 | 15 | 1 | 0 |
| [joke2k__faker-2142](https://github.com/joke2k/faker/pull/2142) | joke2k/faker | 30 | 1 | 2 | 1 |
| [kedro-org__kedro-4580](https://github.com/kedro-org/kedro/pull/4580) | kedro-org/kedro | 68 | 3 | 8 | 0 |
| [matplotlib__matplotlib-29781](https://github.com/matplotlib/matplotlib/pull/29781) | matplotlib/matplotlib | 17 | 1 | 1 | 0 |
| [privacyidea__privacyidea-4251](https://github.com/privacyidea/privacyidea/pull/4251) | privacyidea/privacyidea | 44 | 2 | 1 | 1 |
| [pydata__xarray-9636](https://github.com/pydata/xarray/pull/9636) | pydata/xarray | 1131 | 13 | 10 | 0 |
| [reflex-dev__reflex-4711](https://github.com/reflex-dev/reflex/pull/4711) | reflex-dev/reflex | 1313 | 7 | 18 | 1 |
| [reflex-dev__reflex-4720](https://github.com/reflex-dev/reflex/pull/4720) | reflex-dev/reflex | 161 | 6 | 8 | 1 |
| [run-llama__llama_deploy-458](https://github.com/run-llama/llama_deploy/pull/458) | run-llama/llama_deploy | 60 | 9 | 13 | 1 |
| [stanford-crfm__helm-3467](https://github.com/stanford-crfm/helm/pull/3467) | stanford-crfm/helm | 92 | 5 | 1 | 1 |
| [tox-dev__tox-3388](https://github.com/tox-dev/tox/pull/3388) | tox-dev/tox | 332 | 19 | 5 | 0 |
| [wemake-services__wemake-python-styleguide-3128](https://github.com/wemake-services/wemake-python-styleguide/pull/3128) | wemake-services/wemake-python-styleguide | 53 | 4 | 58 | 1 |

*Also as CSV: [`unsolved.csv`](unsolved.csv).*

## References

- Lex, A. et al. (2014). UpSet: Visualization of intersecting sets. IEEE TVCG 20(12), 1983–1992.

