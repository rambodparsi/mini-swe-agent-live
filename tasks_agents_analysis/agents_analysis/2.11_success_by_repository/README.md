# 2.11 Success by repository

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Success depends strongly on the repository; the largest gap is cfn-lint (mini-SWE-agent 42%, ami-agent 85%, TianxiCode 4%).

## Question

Does each agent's success depend on the repository, and are there repositories where one agent is far better or far worse than the others?

## Why this analysis

A repository where one agent is near-perfect and another near-zero points to something repository-specific (memorised code, an environment problem in one evaluation) rather than general skill. Such repositories can distort benchmark-wide comparisons and are dropped in the robustness check (3.11).

## Data and method

- Gold-passing tasks; resolved share per agent for the 10 repositories with at least 7 such tasks, and
  all other repositories pooled.
- χ² test of independence between repository and success per agent (large repositories only).

## Figures

### Figure 1. Resolved share per repository and agent

![Resolved share per repository and agent](repositories.png)

Cell = % of the repository's tasks resolved; n = tasks; last row = all other repositories pooled.

**How to read it:** Read across a row to compare agents on one repository; a row with a very light and a very dark cell is a repository-specific effect.

## Result

- **aws-cloudformation/cfn-lint** shows the largest gap: mini-SWE-agent 42%, ami-agent 85%,
  TianxiCode 4% (26 tasks).
- conan-io/conan: TianxiCode 97%, ami-agent 66%,
  mini-SWE-agent 31%. aws-cloudformation/cfn-lint: TianxiCode
  4% although many of its cfn-lint patches equal the gold fix (2.5),
  which points to an evaluation problem in that submission.
- Other repositories (140 tasks): mini-SWE-agent 47%,
  ami-agent 65%, TianxiCode 79%.
- χ² p-values (repository vs success): mini-SWE-agent 0.2, ami-agent 0.03, TianxiCode 2e-16.

## Tables

### Table 1. Large repositories

The numbers behind the figure.

**How to read it:** n is small per repository; treat single percentages as rough.

| repository | mini-SWE-agent | ami-agent | TianxiCode | n |
|---|---|---|---|---|
| conan-io/conan | 31 | 65.5 | 96.6 | 29 |
| aws-cloudformation/cfn-lint | 42.3 | 84.6 | 3.8 | 26 |
| deepset-ai/haystack | 43.8 | 56.2 | 100 | 16 |
| matplotlib/matplotlib | 58.3 | 50 | 91.7 | 12 |
| reflex-dev/reflex | 25 | 33.3 | 83.3 | 12 |
| instructlab/instructlab | 27.3 | 45.5 | 36.4 | 11 |
| keras-team/keras | 57.1 | 57.1 | 100 | 7 |
| pdm-project/pdm | 28.6 | 28.6 | 100 | 7 |
| pvlib/pvlib-python | 85.7 | 85.7 | 100 | 7 |
| streamlink/streamlink | 57.1 | 85.7 | 85.7 | 7 |
| other repositories | 47.1 | 65 | 79.3 | 140 |

*Also as CSV: [`large_repositories.csv`](large_repositories.csv).*

### Table 2. All repositories

Resolved share per agent for every repository, largest first.

**How to read it:** Use for looking up a specific repository.

| repository | mini-SWE-agent | ami-agent | TianxiCode | tasks |
|---|---|---|---|---|
| conan-io/conan | 31 | 65.5 | 96.6 | 29 |
| aws-cloudformation/cfn-lint | 42.3 | 84.6 | 3.8 | 26 |
| deepset-ai/haystack | 43.8 | 56.2 | 100 | 16 |
| matplotlib/matplotlib | 58.3 | 50 | 91.7 | 12 |
| reflex-dev/reflex | 25 | 33.3 | 83.3 | 12 |
| instructlab/instructlab | 27.3 | 45.5 | 36.4 | 11 |
| pdm-project/pdm | 28.6 | 28.6 | 100 | 7 |
| streamlink/streamlink | 57.1 | 85.7 | 85.7 | 7 |
| pvlib/pvlib-python | 85.7 | 85.7 | 100 | 7 |
| keras-team/keras | 57.1 | 57.1 | 100 | 7 |
| sphinx-doc/sphinx | 16.7 | 33.3 | 100 | 6 |
| run-llama/llama_deploy | 33.3 | 16.7 | 83.3 | 6 |
| wemake-services/wemake-python-styleguide | 40 | 80 | 40 | 5 |
| sissbruecker/linkding | 60 | 40 | 80 | 5 |
| pylint-dev/pylint | 40 | 60 | 100 | 5 |
| projectmesa/mesa | 60 | 80 | 100 | 5 |
| joke2k/faker | 60 | 80 | 60 | 5 |
| Kozea/WeasyPrint | 60 | 80 | 100 | 5 |
| python-babel/babel | 60 | 80 | 100 | 5 |
| dynaconf/dynaconf | 25 | 75 | 100 | 4 |
| ipython/ipython | 50 | 100 | 100 | 4 |
| beeware/briefcase | 75 | 100 | 50 | 4 |
| stanfordnlp/dspy | 25 | 75 | 50 | 4 |
| yt-dlp/yt-dlp | 50 | 75 | 100 | 4 |
| pydata/xarray | 25 | 50 | 75 | 4 |
| pybamm-team/PyBaMM | 100 | 100 | 66.7 | 3 |
| beetbox/beets | 33.3 | 66.7 | 100 | 3 |
| koxudaxi/datamodel-code-generator | 33.3 | 100 | 100 | 3 |
| pytorch/torchtune | 33.3 | 33.3 | 100 | 3 |
| jupyterlab/jupyter-ai | 0 | 33.3 | 100 | 3 |

*First 30 of 66 rows; the full table is [`all_repositories.csv`](all_repositories.csv).*

