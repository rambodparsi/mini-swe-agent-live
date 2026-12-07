# 1.2 Issue text profile

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** The median issue has 151 words; 66% contain code but only 14% a traceback, and 29% name a file the fix changes.

## Question

How much does a typical issue tell the solver? How long is it, does it contain code, an error trace or an expected-vs-actual statement, and does it already name the file or function that has to change?

## Why this analysis

The issue text is the agent's main input: everything it knows about the problem comes from there (plus the code). Issues that name the file to change, or show a traceback pointing into it, should make localization easier; very short issues may leave the intended behaviour open. These properties become candidate explanations in Level 3 (3.1, 3.7).

## Data and method

- Source: `task_analysis/T2_description_quality.csv` and `T3_help_in_description.csv` (scripted columns, no LLM).
- Length = words of the dataset's `problem_statement`.
- Script flags (regular expressions in `minilab/scripts/task_tables.py`): code block (Markdown fence), traceback
  (`Traceback (most recent call last)` or `File "…", line N`, also inside escaped logs), expected-vs-actual
  wording, link to a GitHub PR/commit.
- "Names a changed file/function": a file path (or dotted module name) or function name changed by the gold
  patch appears in the issue text.
- Hint text (`hints_text`, maintainer comments before the fix) is counted separately: only ami-agent received
  it (68% of its prompts).

## Figures

### Figure 1. Issue length and content

![Issue length and content](issue_text.png)

(a) Words per issue on a log scale; dashed line = median. (b) Share of issues with each property.

**How to read it:** In (a), the bulk of issues sits between about 100 and 250 words, with a long tail of very long issues (pasted logs). In (b), each bar is independent: an issue can have several properties.

## Result

- **Short issues with a long tail:** median 151 words (quartiles 96–252,
  maximum 4418); 10% are longer than 500 words.
- **Code is common, error traces are not:** 66% contain a code block, but only
  14% a traceback and 14% an expected-vs-actual
  statement; 4% link a PR or commit.
- **Issues seldom say where to change code:** 29% name a file and
  36% a function that the gold patch changes. Finding the place is
  therefore usually part of the task.
- 70% of tasks also have hint text (median 118 words). ami-agent received it in
  68% of its prompts and the failing test names in 97%; mini-SWE-agent and TianxiCode
  received neither (see the caveats in the top-level README).

## Tables

### Table 1. What the issues contain

Number and share of the 300 issues with each scripted property, and the column it comes from.

**How to read it:** Read each row on its own; the shares do not add up to 100%.

| property | column | tasks | share pct |
|---|---|---|---|
| has code block | has_code_block | 198 | 66 |
| has traceback | has_traceback | 42 | 14 |
| states expected vs actual | has_expected_actual | 43 | 14.3 |
| names a changed file | mentions_gold_file | 87 | 29 |
| names a changed function | mentions_gold_function | 108 | 36 |
| links a PR/commit | has_pr_or_commit_link | 13 | 4.3 |

*Also as CSV: [`properties.csv`](properties.csv).*

### Table 2. Issue length in words

Minimum, quartiles, median, maximum and mean issue length.

**How to read it:** The mean is far above the median because a few issues paste very long logs.

| min | q1 | median | q3 | max | mean |
|---|---|---|---|---|---|
| 2 | 96.75 | 151 | 252.5 | 4,418 | 256 |

*Also as CSV: [`length.csv`](length.csv).*

### Table 3. Shortest and longest issues

The three shortest and three longest issues, with their traceback flag and clarity label.

**How to read it:** Open the links to see how little (or how much) text the agent got; very short issues are often still clear when the title says everything.

| instance id | repo | issue words | has traceback | clarity |
|---|---|---|---|---|
| [kozea__weasyprint-2405](https://github.com/Kozea/WeasyPrint/pull/2405) | Kozea/WeasyPrint | 2 | ✗ | 3 |
| [deepset-ai__haystack-8981](https://github.com/deepset-ai/haystack/pull/8981) | deepset-ai/haystack | 4 | ✗ | 1 |
| [instructlab__instructlab-2572](https://github.com/instructlab/instructlab/pull/2572) | instructlab/instructlab | 12 | ✗ | 3 |
| [jupyterlab__jupyter-ai-1125](https://github.com/jupyterlab/jupyter-ai/pull/1125) | jupyterlab/jupyter-ai | 4418 | ✓ | 1 |
| [pdm-project__pdm-3374](https://github.com/pdm-project/pdm/pull/3374) | pdm-project/pdm | 2294 | ✗ | 1 |
| [aws-cloudformation__cfn-lint-3779](https://github.com/aws-cloudformation/cfn-lint/pull/3779) | aws-cloudformation/cfn-lint | 2137 | ✗ | 0 |

*Also as CSV: [`examples.csv`](examples.csv).*

## References

- Jimenez, C. E. et al. (2024). SWE-bench: Can language models resolve real-world GitHub issues? ICLR 2024. arXiv:2310.06770.
- Zhang, L. et al. (2025). SWE-bench Goes Live! NeurIPS 2025 Datasets & Benchmarks. arXiv:2505.23419.

