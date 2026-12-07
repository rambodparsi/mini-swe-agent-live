# 1.1 Dataset composition

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** 300 tasks from 70 repositories (conan and cfn-lint alone give 19%), 197 bug fixes and 93 feature requests, exactly 50 tasks per month.

## Question

What is SWE-bench-Live lite made of: which repositories, which kinds of task and which time span? Is any single repository or task kind large enough to dominate a benchmark-wide number?

## Why this analysis

Every later number is an average over these tasks, so it is only as general as the task mix behind it. A benchmark where two repositories hold a fifth of the tasks can move several points when an agent happens to do well or badly on those two. The time span matters because SWE-bench-Live was built from recent issues to limit training-data contamination (Zhang et al. 2025).

## Data and method

- Source: `dataset/SWE-bench-Live_lite/lite.csv` (fixed dataset revision) and the task-type label in
  `task_analysis/T1_task_profile.csv`.
- Task type is the GPT-5.1 label with the SWE-PolyBench classes bug fix, feature request, refactoring and other,
  judged from the issue text only (Rashid et al. 2025).
- Tasks are counted per repository, per task type and per creation month of the GitHub issue/PR (`created_at`).

## Figures

### Figure 1. Repositories, task types and creation months

![Repositories, task types and creation months](composition.png)

(a) Tasks per repository, the 12 largest repositories by name and the remaining 58 pooled in grey. (b) Task type. (c) Tasks per issue month.

**How to read it:** Long bars in (a) are repositories that weigh heavily in every average; the grey bar shows how much of the benchmark comes from repositories with only a few tasks each. Equal bars in (c) mean lite was sampled evenly by month.

## Result

- **300 tasks from 70 repositories.** The two largest, conan-io/conan (30 tasks) and
  aws-cloudformation/cfn-lint (26), hold 19% of the benchmark; only 6 repositories have
  10 or more tasks, and 21 contribute a single task.
- **Mostly bug fixes:** 197 bug fixes, 93 feature requests,
  6 refactorings and 4 other.
- **Exactly 50 tasks per month** over 6 months (2024-10 to 2025-03): lite is
  sampled evenly by month, so a time trend (3.10) is not confounded by unequal month sizes.
- Consequence for later levels: conan and cfn-lint can sway benchmark-wide results; Level 2 (2.11) and Level 3
  (3.11) therefore check results per repository and without these two.

## Tables

### Table 1. Tasks per repository

One row per repository, largest first, with its share of the benchmark, how many of its tasks are bug fixes and feature requests, and one example task.

**How to read it:** Repositories at the top dominate repository-level effects; `first_task` is a real task id you can look up in `dataset/SWE-bench-Live_lite/lite.csv`.

| repo | tasks | share % | bug fix | feature request | first task |
|---|---|---|---|---|---|
| conan-io/conan | 30 | 10 | 12 | 15 | conan-io__conan-17092 |
| aws-cloudformation/cfn-lint | 26 | 8.7 | 22 | 4 | aws-cloudformation__cfn-lint-3749 |
| deepset-ai/haystack | 16 | 5.3 | 8 | 7 | deepset-ai__haystack-8489 |
| matplotlib/matplotlib | 12 | 4 | 11 | 1 | matplotlib__matplotlib-28933 |
| reflex-dev/reflex | 12 | 4 | 10 | 2 | reflex-dev__reflex-4087 |
| instructlab/instructlab | 11 | 3.7 | 2 | 9 | instructlab__instructlab-2526 |
| run-llama/llama_deploy | 8 | 2.7 | 2 | 5 | run-llama__llama_deploy-330 |
| pdm-project/pdm | 7 | 2.3 | 6 | 1 | pdm-project__pdm-3237 |
| pvlib/pvlib-python | 7 | 2.3 | 5 | 1 | pvlib__pvlib-python-2249 |
| pydata/xarray | 7 | 2.3 | 4 | 2 | pydata__xarray-10076 |
| streamlink/streamlink | 7 | 2.3 | 6 | 1 | streamlink__streamlink-6242 |
| keras-team/keras | 7 | 2.3 | 7 | 0 | keras-team__keras-20389 |
| sphinx-doc/sphinx | 6 | 2 | 4 | 2 | sphinx-doc__sphinx-12975 |
| Kozea/WeasyPrint | 5 | 1.7 | 4 | 1 | kozea__weasyprint-2300 |
| wemake-services/wemake-python-styleguide | 5 | 1.7 | 1 | 4 | wemake-services__wemake-python-styleguide-3114 |
| sissbruecker/linkding | 5 | 1.7 | 1 | 4 | sissbruecker__linkding-971 |
| pylint-dev/pylint | 5 | 1.7 | 4 | 1 | pylint-dev__pylint-10044 |
| python-babel/babel | 5 | 1.7 | 5 | 0 | python-babel__babel-1141 |
| projectmesa/mesa | 5 | 1.7 | 3 | 2 | projectmesa__mesa-2394 |
| privacyidea/privacyidea | 5 | 1.7 | 4 | 1 | privacyidea__privacyidea-4206 |
| joke2k/faker | 5 | 1.7 | 4 | 0 | joke2k__faker-2142 |
| kedro-org/kedro | 5 | 1.7 | 2 | 2 | kedro-org__kedro-4387 |
| ipython/ipython | 4 | 1.3 | 4 | 0 | ipython__ipython-14695 |
| huggingface/smolagents | 4 | 1.3 | 3 | 1 | huggingface__smolagents-285 |
| beeware/briefcase | 4 | 1.3 | 2 | 1 | beeware__briefcase-2075 |
| yt-dlp/yt-dlp | 4 | 1.3 | 4 | 0 | yt-dlp__yt-dlp-11425 |
| PyPSA/PyPSA | 4 | 1.3 | 3 | 1 | pypsa__pypsa-1091 |
| dynaconf/dynaconf | 4 | 1.3 | 2 | 2 | dynaconf__dynaconf-1225 |
| stanfordnlp/dspy | 4 | 1.3 | 2 | 2 | stanfordnlp__dspy-1609 |
| pytorch/torchtune | 3 | 1 | 2 | 1 | pytorch__torchtune-1806 |

*First 30 of 70 rows; the full table is [`repositories.csv`](repositories.csv).*

### Table 2. Task types

Number and share of tasks per GPT-5.1 task-type label.

**How to read it:** Shares add up to 100%; refactoring and other are too small to analyse separately and are pooled later.

| task type | tasks | share pct |
|---|---|---|
| bug_fix | 197 | 65.7 |
| feature_request | 93 | 31 |
| refactoring | 6 | 2 |
| other | 4 | 1.3 |

*Also as CSV: [`task_types.csv`](task_types.csv).*

### Table 3. Tasks per creation month

Number of tasks whose issue/PR was created in each month.

**How to read it:** Equal counts show lite is a month-stratified sample.

| month | tasks |
|---|---|
| 2024-10 | 50 |
| 2024-11 | 50 |
| 2024-12 | 50 |
| 2025-01 | 50 |
| 2025-02 | 50 |
| 2025-03 | 50 |

*Also as CSV: [`months.csv`](months.csv).*

### Table 4. Example task of each type

The earliest task of each task type, with a link to its pull request on GitHub.

**How to read it:** Open a link to see what a task of that type looks like in practice.

| instance id | repo | task type | created |
|---|---|---|---|
| [conan-io__conan-17092](https://github.com/conan-io/conan/pull/17092) | conan-io/conan | feature_request | 2024-10-01 12:20:09 |
| [conan-io__conan-17102](https://github.com/conan-io/conan/pull/17102) | conan-io/conan | other | 2024-10-02 15:35:31 |
| [tox-dev__tox-3388](https://github.com/tox-dev/tox/pull/3388) | tox-dev/tox | bug_fix | 2024-10-02 19:42:06 |
| [run-llama__llama_deploy-372](https://github.com/run-llama/llama_deploy/pull/372) | run-llama/llama_deploy | refactoring | 2024-11-20 15:06:44 |

*Also as CSV: [`examples.csv`](examples.csv).*

## References

- Zhang, L. et al. (2025). SWE-bench Goes Live! NeurIPS 2025 Datasets & Benchmarks. arXiv:2505.23419.
- Rashid, M. S. et al. (2025). SWE-PolyBench: A multi-language benchmark for repository level evaluation of coding agents. arXiv:2504.08703.

