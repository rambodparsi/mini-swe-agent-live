# 1.10 Tasks whose gold patch fails

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** 26 reference fixes fail on our server, clustered in 12 repositories; ami-agent's leaderboard run still solves 15 of them, so the failures are mainly our environment, not broken tasks.

## Question

For which tasks does the reference (gold) fix itself fail in our evaluation environment, what do these tasks have in common, and are they unsolvable or just unsolvable on our server?

## Why this analysis

A task whose gold patch fails cannot be resolved by any agent in that environment, so including it would count an environment problem as an agent failure. This analysis justifies using the gold-passing tasks as the main denominator and documents the problem for the benchmark maintainers.

## Data and method

- Gold patches evaluated with the SWE-bench-Live evaluator in the same Docker images as mini-SWE-agent
  (`agent_runs/gold_patch/results/results.json`).
- Failing tasks per repository; features of failing vs passing tasks compared with Mann–Whitney U.
- For each failing task, whether each agent's run counts it as resolved (mini-SWE-agent: our server;
  ami-agent and TianxiCode: their own evaluation).

## Figures

### Figure 1. Where gold patches fail, and who still solves those tasks

![Where gold patches fail, and who still solves those tasks](gold_failures.png)

(a) Repositories with at least one failing gold patch: failing (orange) and passing (grey) gold patches. (b) How many of the 26 gold-failing tasks each agent's results count as resolved.

**How to read it:** A repository whose bar is all orange fails completely in our environment. In (b), a high bar for a leaderboard agent means those tasks are solvable in another environment.

## Result

- **26 gold patches fail**, in 12 repositories; every task of geopandas, urllib3, python-telegram-bot, smolagents fails.
- **No task feature separates failing from passing tasks** at p < 0.05; the closest is
  fix lines (median 42 vs 24,
  p = 0.063).
- **ami-agent's leaderboard run resolves 15 of them**, TianxiCode 5 and
  mini-SWE-agent 1. The failures are therefore mostly specific to our server (network access,
  package versions), not broken tasks.
- Main denominator for Levels 2–3: the gold-passing tasks; all 300 tasks are a robustness check (3.11).

## Tables

### Table 1. Gold-failing vs gold-passing tasks

Median of each task feature in the two groups, with the Mann–Whitney p-value.

**How to read it:** A small p would mean failing tasks differ systematically; none is below 0.05 here.

| feature | median gold passes | median gold fails | mann whitney p |
|---|---|---|---|
| fix lines | 24 | 42 | 0.06 |
| fix files | 2 | 2.5 | 0.24 |
| F2P tests | 2 | 1 | 0.12 |
| P2P tests | 1,709.5 | 1,710 | 0.61 |
| issue words | 150 | 159.5 | 0.52 |
| clarity | 1 | 1 | 0.08 |

*Also as CSV: [`comparison.csv`](comparison.csv).*

### Table 2. The gold-failing tasks

Every task whose gold patch fails on our server, with fix size, F2P tests and whether each agent resolved it.

**How to read it:** ✓ under a leaderboard agent marks a task that is solvable outside our environment.

| instance id | repo | gold lines | fail to pass | resolved mini | resolved ami | resolved tianxi |
|---|---|---|---|---|---|---|
| [bridgecrewio__checkov-6893](https://github.com/bridgecrewio/checkov/pull/6893) | bridgecrewio/checkov | 42 | 1 | ✗ | ✓ | ✗ |
| [conan-io__conan-17266](https://github.com/conan-io/conan/pull/17266) | conan-io/conan | 27 | 1 | ✗ | ✓ | ✓ |
| [cyclotruc__gitingest-134](https://github.com/cyclotruc/gitingest/pull/134) | cyclotruc/gitingest | 1 | 2 | ✗ | ✗ | ✗ |
| [geopandas__geopandas-3471](https://github.com/geopandas/geopandas/pull/3471) | geopandas/geopandas | 2 | 7 | ✗ | ✓ | ✗ |
| [huggingface__smolagents-285](https://github.com/huggingface/smolagents/pull/285) | huggingface/smolagents | 67 | 1 | ✗ | ✓ | ✗ |
| [huggingface__smolagents-405](https://github.com/huggingface/smolagents/pull/405) | huggingface/smolagents | 15 | 1 | ✗ | ✓ | ✗ |
| [huggingface__smolagents-731](https://github.com/huggingface/smolagents/pull/731) | huggingface/smolagents | 8 | 3 | ✗ | ✗ | ✗ |
| [huggingface__smolagents-843](https://github.com/huggingface/smolagents/pull/843) | huggingface/smolagents | 42 | 2 | ✗ | ✓ | ✗ |
| [kedro-org__kedro-4406](https://github.com/kedro-org/kedro/pull/4406) | kedro-org/kedro | 28 | 1 | ✗ | ✓ | ✗ |
| [kedro-org__kedro-4408](https://github.com/kedro-org/kedro/pull/4408) | kedro-org/kedro | 8 | 1 | ✗ | ✓ | ✗ |
| [kedro-org__kedro-4427](https://github.com/kedro-org/kedro/pull/4427) | kedro-org/kedro | 32 | 6 | ✗ | ✓ | ✗ |
| [privacyidea__privacyidea-4206](https://github.com/privacyidea/privacyidea/pull/4206) | privacyidea/privacyidea | 47 | 1 | ✗ | ✗ | ✗ |
| [privacyidea__privacyidea-4223](https://github.com/privacyidea/privacyidea/pull/4223) | privacyidea/privacyidea | 63 | 1 | ✗ | ✗ | ✗ |
| [privacyidea__privacyidea-4226](https://github.com/privacyidea/privacyidea/pull/4226) | privacyidea/privacyidea | 26 | 1 | ✗ | ✓ | ✗ |
| [pydata__xarray-10076](https://github.com/pydata/xarray/pull/10076) | pydata/xarray | 448 | 1 | ✓ | ✗ | ✓ |
| [pydata__xarray-9765](https://github.com/pydata/xarray/pull/9765) | pydata/xarray | 53 | 1 | ✗ | ✗ | ✓ |
| [pydata__xarray-9971](https://github.com/pydata/xarray/pull/9971) | pydata/xarray | 11 | 2 | ✗ | ✗ | ✗ |
| [pypsa__pypsa-1091](https://github.com/PyPSA/PyPSA/pull/1091) | PyPSA/PyPSA | 117 | 1 | ✗ | ✓ | ✗ |
| [pypsa__pypsa-1112](https://github.com/PyPSA/PyPSA/pull/1112) | PyPSA/PyPSA | 285 | 13 | ✗ | ✓ | ✗ |
| [pypsa__pypsa-1195](https://github.com/PyPSA/PyPSA/pull/1195) | PyPSA/PyPSA | 154 | 1 | ✗ | ✗ | ✗ |
| [python-telegram-bot__python-telegram-bot-4617](https://github.com/python-telegram-bot/python-telegram-bot/pull/4617) | python-telegram-bot/python-telegram-bot | 1526 | 1 | ✗ | ✗ | ✗ |
| [python-telegram-bot__python-telegram-bot-4626](https://github.com/python-telegram-bot/python-telegram-bot/pull/4626) | python-telegram-bot/python-telegram-bot | 72 | 1 | ✗ | ✓ | ✗ |
| [python-telegram-bot__python-telegram-bot-4673](https://github.com/python-telegram-bot/python-telegram-bot/pull/4673) | python-telegram-bot/python-telegram-bot | 333 | 4 | ✗ | ✗ | ✗ |
| [run-llama__llama_deploy-330](https://github.com/run-llama/llama_deploy/pull/330) | run-llama/llama_deploy | 128 | 2 | ✗ | ✓ | ✓ |
| [run-llama__llama_deploy-356](https://github.com/run-llama/llama_deploy/pull/356) | run-llama/llama_deploy | 27 | 1 | ✗ | ✓ | ✓ |
| [urllib3__urllib3-3527](https://github.com/urllib3/urllib3/pull/3527) | urllib3/urllib3 | 28 | 3 | ✗ | ✗ | ✗ |

*Also as CSV: [`failing_tasks.csv`](failing_tasks.csv).*

## References

- Zhang, L. et al. (2025). SWE-bench Goes Live! NeurIPS 2025 Datasets & Benchmarks. arXiv:2505.23419.
- Mann, H. B. & Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger than the other. Annals of Mathematical Statistics 18(1), 50–60.

