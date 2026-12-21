# Part 1: the tasks

What the 300 SWE-bench-Live lite tasks look like, before any agent comes in. The analysis set is the **274 tasks whose
gold patch passes on our server**; nothing else is excluded. The 26 tasks whose gold patch fails are shown only for
comparison.

All features are computed by [`analyse_tasks.py`](analyse_tasks.py) from the dataset (`dataset/SWE-bench-Live_lite`,
revision `babb27e`). There are no LLM labels. Agent results (mini-SWE-agent, ami-agent final) appear only in T1 and F1.

```bash
python main_experiment/task_agent_sampling/1_tasks/analyse_tasks.py      # from the repository root
```

## Outputs

| Table | Content |
|---|---|
| [`tasks.csv`](tables/tasks.csv) | one row per task, all features |
| [`T1_overview.csv`](tables/T1_overview.csv) | tasks, gold passes, mini-SWE-agent and ami-agent resolved |
| [`T2_repositories.csv`](tables/T2_repositories.csv) | per repository: tasks, gold passes, median fix size, median FAIL_TO_PASS |
| [`T3_months.csv`](tables/T3_months.csv) | per month of issue creation |
| [`T4_features_gold_passes_vs_fails.csv`](tables/T4_features_gold_passes_vs_fails.csv) | every feature: median, IQR, mean, max (or share), for all 300, the 274 and the 26, with p-values (Mann–Whitney / Fisher) |
| [`T5_fix_size_bands.csv`](tables/T5_fix_size_bands.csv) | the 274 tasks by changed source lines × source files |
| [`T6_spearman.csv`](tables/T6_spearman.csv) | Spearman correlations between the main features (274 tasks) |
| [`T7_gold_fails.csv`](tables/T7_gold_fails.csv) | the 26 tasks whose gold patch fails |

Feature definitions:
- **Gold fix:** counts only the gold patch's Python source files. Test files use the Stage 1 rule. Documentation
  means `.md`, `.rst`, `docs/`, changelogs and news files, and other non-`.py` files are counted separately.
  Functions are the functions and classes named in the hunk headers or defined on changed lines.
- **Issue:** "names a gold file" means the issue contains the file's path, its name or its dotted module path.
  "Names a gold function" means it contains the name of a changed function, matched as a whole word, for names of 4
  or more characters.

## How to read the figures and tables

- **Colours:** blue is the 274 tasks whose gold patch passes (the analysis set), orange the 26 whose gold patch fails.
  F1 uses one colour per row.
- **Median and IQR:** the median is the middle value, so half the tasks lie below it. The IQR (interquartile range)
  is the middle half of the tasks, from the 25th to the 75th percentile. These are used instead of mean values,
  because a few very large tasks pull the mean up.
- **Log scale:** an axis marked 10⁰, 10¹, 10², 10³ is logarithmic, with each step 10 times the previous one (1, 10,
  100, 1,000). It is used where values range from 1 to more than 1,000, so small and large tasks are both visible.
- **Spearman ρ (rho):** the correlation of two features by rank, from −1 to 1.
  - 1 means that when one is higher, the other is always higher too.
  - 0 means no relation; −1 means the opposite direction.
  - As a rough guide, 0.1 is weak, 0.3 moderate and 0.5 or more strong.
- **p-value:** the probability of a difference at least this large between the two groups if there were no real
  difference. Below 0.05 is usually called significant.
  - Mann–Whitney compares numbers, such as lengths; Fisher's exact test compares shares, such as "has a traceback".
  - With 26 tasks in one group, only large differences can reach significance.

## Results

### Overview

![F1](figures/F1_overview.png)

*F1: each bar is a number of tasks. The agent bars count resolved tasks among the 274 gold-passing tasks; the
percentage is their share of the 274. mini-SWE-agent and ami-agent are two separate counts of the same 274 tasks,
not consecutive steps.*

| Set | Tasks | Share of 300 | Share of 274 |
|---|---|---|---|
| SWE-bench-Live lite tasks | 300 | 100% | – |
| gold patch passes on our server | 274 | 91.3% | 100% |
| mini-SWE-agent resolves | 122 | – | 44.5% |
| ami-agent resolves (final) | 145 | – | 52.9% |

The gold patch passes on 274 of the 300 tasks (91%). On these 274 tasks, mini-SWE-agent resolves 122 (44.5%) and
ami-agent 145 (52.9%, final result on our server).

### Repositories and time

![F2](figures/F2_repositories.png)

*F2: one bar per repository, for the 20 repositories with the most tasks. Blue is the tasks whose gold patch passes,
orange those whose gold patch fails; the whole bar is the repository's tasks.*

Repositories with 5 or more tasks (T2; "median lines" is the median changed source lines of the gold fix):

| Repository | Tasks | Gold passes | Share of 274 | Median lines | Median FAIL_TO_PASS |
|---|---|---|---|---|---|
| conan-io/conan | 30 | 29 | 10.6% | 16 | 2 |
| aws-cloudformation/cfn-lint | 26 | 26 | 9.5% | 15 | 1 |
| deepset-ai/haystack | 16 | 16 | 5.8% | 28.5 | 2 |
| matplotlib/matplotlib | 12 | 12 | 4.4% | 16 | 1 |
| reflex-dev/reflex | 12 | 12 | 4.4% | 20.5 | 2.5 |
| instructlab/instructlab | 11 | 11 | 4.0% | 41 | 3 |
| run-llama/llama_deploy | 8 | 6 | 2.2% | 56.5 | 2.5 |
| pdm-project/pdm | 7 | 7 | 2.6% | 22 | 1 |
| pvlib/pvlib-python | 7 | 7 | 2.6% | 79 | 3 |
| pydata/xarray | 7 | 4 | 1.5% | 14 | 2 |
| streamlink/streamlink | 7 | 7 | 2.6% | 20 | 3 |
| keras-team/keras | 7 | 7 | 2.6% | 35 | 1 |
| sphinx-doc/sphinx | 6 | 6 | 2.2% | 68.5 | 4 |
| Kozea/WeasyPrint | 5 | 5 | 1.8% | 13 | 1 |
| wemake-services/wemake-python-styleguide | 5 | 5 | 1.8% | 31 | 2 |
| sissbruecker/linkding | 5 | 5 | 1.8% | 13 | 2 |
| pylint-dev/pylint | 5 | 5 | 1.8% | 10 | 1 |
| python-babel/babel | 5 | 5 | 1.8% | 8 | 5 |
| projectmesa/mesa | 5 | 5 | 1.8% | 21 | 2 |
| privacyidea/privacyidea | 5 | 2 | 0.7% | 44 | 1 |
| joke2k/faker | 5 | 5 | 1.8% | 30 | 1 |
| kedro-org/kedro | 5 | 2 | 0.7% | 29 | 1 |

- **Repositories:** the 274 tasks come from 66 repositories.
  - **Two repositories dominate:** conan (29) and cfn-lint (26), together 20% of the tasks.
  - **Most are small:** 34 repositories have at most 2 tasks, and 20 have only one.
  - Any sample needs a cap per repository, or conan and cfn-lint will dominate it.
- **Time:** every month from October 2024 to March 2025 has exactly 50 tasks
  ([F3](figures/F3_months.png), T3). After removing tasks where gold fails, each month keeps 40–49 of them.

  | Month | Tasks | Gold passes | Repositories |
  |---|---|---|---|
  | 2024-10 | 50 | 49 | 25 |
  | 2024-11 | 50 | 45 | 26 |
  | 2024-12 | 50 | 45 | 23 |
  | 2025-01 | 50 | 40 | 30 |
  | 2025-02 | 50 | 47 | 32 |
  | 2025-03 | 50 | 48 | 27 |
- **Where gold fails:** the 26 failing tasks cluster in a few repositories (T7):
  - smolagents 4 of 4; kedro, privacyidea, xarray, PyPSA and python-telegram-bot 3 each; llama_deploy 2.
  - These tasks need things our server does not provide, such as network access.

### Size of the issue, the fix and the tests

![F4](figures/F4_distributions.png)

*F4: histograms. Each bar counts the tasks whose value falls in that range, with blue (gold passes) and orange (gold
fails) stacked. The dashed line is the median of the 274 tasks. The x-axes are logarithmic (see above). A peak at
the left means most tasks are small; the long tail to the right is the few very large ones.*

Medians for the 274 tasks, with interquartile ranges (IQR) from T4:

| Feature | Median | IQR | Max |
|---|---|---|---|
| issue length (words) | 150 | 96–249 | 4,418 |
| gold fix: changed source lines | 20 | 7–50 | 1,313 (reflex-4711) |
| gold fix: source files | 1 | 1–2 | 46 |
| gold fix: hunks | 3 | 1–6 | 92 |
| gold fix: functions | 2 | 1–6 | 65 |
| FAIL_TO_PASS tests | 2 | 1–4 | 64 |
| PASS_TO_PASS tests | 1,710 | 736–4,063 | 15,184 |

**All of these are skewed; the median is a better guide than the mean.**

- **Fix size:**
  - 60% of the gold fixes change one source file, and 41 tasks change four or more.
  - 54 fixes change at most 5 lines, and 28 change more than 150.
  - 3 cfn-lint fixes change no Python file at all: 3767, 3779, 3982 change JSON schema files.
- **Extra files in the gold patch:**
  - 54 add a new file;
  - 71 also change documentation;
  - 56 change other non-Python files;
  - only 1 contains a test file (fonttools-3726, its test data).
- **Tests:** 47% of the tasks are decided by a single FAIL_TO_PASS test, and 29 have ten or more.

Size bands of the gold fix (T5): the rows are changed source lines, the columns are source files.

| lines \ files | 0 | 1 | 2 | 3 | 4+ | all |
|---|---|---|---|---|---|---|
| 0 (no `.py` change) | 3 | | | | | 3 |
| 1–5 | | 47 | 4 | | | 51 |
| 6–15 | | 54 | 7 | 5 | 1 | 67 |
| 16–50 | | 41 | 27 | 8 | 9 | 85 |
| 51–150 | | 13 | 8 | 6 | 13 | 40 |
| >150 | | 8 | 1 | 1 | 18 | 28 |

### What the issue says

![F5](figures/F5_issue_contents.png)

*F5: the share of tasks whose issue has each property, from 0 (none) to 1 (all). The blue bar is the 274 tasks and
the orange bar the 26 whose gold patch fails.*

| Issue property | Gold passes (274) | Gold fails (26) |
|---|---|---|
| contains code | 70% | 58% |
| contains a traceback | 11% | 12% |
| contains a link | 52% | 65% |
| names a file of the gold fix | 25% | 35% |
| names a function of the gold fix | 35% | 42% |
| has hints (`hints_text`) | 70% | 69% |

Of the 274 issues:
- **Code:** 70% contain code, 68% as a fenced code block.
- **Links:** 52% contain a link.
- **Tracebacks:** only 11% contain one.
- **Hints:** 70% come with `hints_text` (the issue's discussion); 81 have none.
- **Pointers to the fix:**
  - 25% name a file the gold fix changes, and 35% a changed function.
  - 43% name at least one of the two.
  - So most issues do not point at where the fix goes.

### How the features relate

![F6](figures/F6_issue_vs_fix_size.png)

*F6: one dot per task, with both axes logarithmic. If long issues had large fixes, the dots would rise from bottom
left to top right; they form a cloud with no direction (ρ = 0.01).*

![F7](figures/F7_correlations.png)

*F7: the Spearman correlation (ρ) of each pair of features, on the 274 tasks. Red is positive, blue negative and
white none; the darker the colour, the stronger the correlation. The diagonal is always 1 (a feature with itself).*

| | issue words | gold lines | gold files | gold hunks | gold functions | F2P tests | P2P tests | hint words |
|---|---|---|---|---|---|---|---|---|
| issue words | 1 | 0.01 | −0.06 | −0.03 | −0.03 | −0.01 | −0.04 | 0.19 |
| gold lines | 0.01 | 1 | 0.58 | 0.80 | 0.82 | 0.37 | −0.09 | 0.05 |
| gold files | −0.06 | 0.58 | 1 | 0.74 | 0.72 | 0.36 | −0.07 | 0.08 |
| gold hunks | −0.03 | 0.80 | 0.74 | 1 | 0.85 | 0.37 | −0.08 | 0.08 |
| gold functions | −0.03 | 0.82 | 0.72 | 0.85 | 1 | 0.36 | −0.06 | 0.08 |
| F2P tests | −0.01 | 0.37 | 0.36 | 0.37 | 0.36 | 1 | 0.00 | 0.04 |
| P2P tests | −0.04 | −0.09 | −0.07 | −0.08 | −0.06 | 0.00 | 1 | 0.15 |
| hint words | 0.19 | 0.05 | 0.08 | 0.08 | 0.08 | 0.04 | 0.15 | 1 |

- **The measures of fix size move together.** Changed lines, files, hunks and functions all correlate at Spearman ρ
  0.58–0.85. One of them (changed lines) is enough to describe fix size.
- **More code, more tests:** the number of FAIL_TO_PASS tests rises moderately with fix size (ρ ≈ 0.37).
- **Issue length says nothing about fix size** (ρ = 0.01). A long issue is not a big fix. Issue length goes a little
  with hint length (ρ = 0.19).
- **PASS_TO_PASS count** is a property of the repository's test suite, not of the task. It does not correlate with
  anything here.

### Do the 26 tasks whose gold fails differ?

Hardly (T4). The main features, as median or share, with the p-value of the difference:

| Feature | Gold passes (274) | Gold fails (26) | p |
|---|---|---|---|
| issue length (words) | 150 | 159.5 | 0.52 |
| code blocks in the issue | 1 | 0.5 | 0.047 |
| gold fix: changed source lines | 20 | 35.5 | 0.12 |
| gold fix: source files | 1 | 1 | 0.74 |
| gold fix: hunks | 3 | 4 | 0.19 |
| gold fix: functions | 2 | 3 | 0.24 |
| FAIL_TO_PASS tests | 2 | 1 | 0.12 |
| PASS_TO_PASS tests | 1,710 | 1,710 | 0.61 |
| issue contains code | 70% | 58% | 0.19 |
| issue names a gold file | 25% | 35% | 0.35 |
| has `rebuild_cmds` | 15% | 0% | 0.03 |

Summary:
- Their gold fixes are somewhat larger: median 36 changed lines against 20, and 4 hunks against 3. Their issues have
  fewer code blocks. None of these differences is significant (p ≥ 0.05) except code blocks (p = 0.047).
- None of them has `rebuild_cmds` (p = 0.03), against 15% of the 274.
- Removing them does not change the profile of the dataset; what it changes is the mix of repositories (see above).

## What this means for sampling

1. **Fix size:** use one measure, changed source lines, in the bands of T5. Files, hunks and functions add little to
   it.
2. **Repositories:** cap the number of tasks per repository; conan and cfn-lint alone are 20% of the 274.
3. **Issue features vary independently of fix size**, and can be checked for balance after sampling rather than
   stratified on. These are issue length, code, traceback and naming the gold file or function.
4. **Month:** needs no stratification; the months are balanced.

Part 2 adds the agents and shows how the four outcome categories (both pass, mini only, ami only, both fail) differ in
these features.

<details>
<summary>The 26 tasks whose gold patch fails (T7)</summary>

| Task | Gold lines | FAIL_TO_PASS |
|---|---|---|
| bridgecrewio__checkov-6893 | 0 | 1 |
| conan-io__conan-17266 | 27 | 1 |
| cyclotruc__gitingest-134 | 1 | 2 |
| geopandas__geopandas-3471 | 1 | 7 |
| huggingface__smolagents-285 | 67 | 1 |
| huggingface__smolagents-405 | 15 | 1 |
| huggingface__smolagents-731 | 8 | 3 |
| huggingface__smolagents-843 | 42 | 2 |
| kedro-org__kedro-4406 | 21 | 1 |
| kedro-org__kedro-4408 | 3 | 1 |
| kedro-org__kedro-4427 | 29 | 6 |
| privacyidea__privacyidea-4206 | 47 | 1 |
| privacyidea__privacyidea-4223 | 63 | 1 |
| privacyidea__privacyidea-4226 | 26 | 1 |
| pydata__xarray-10076 | 437 | 1 |
| pydata__xarray-9765 | 51 | 1 |
| pydata__xarray-9971 | 0 | 2 |
| pypsa__pypsa-1091 | 113 | 1 |
| pypsa__pypsa-1112 | 281 | 13 |
| pypsa__pypsa-1195 | 78 | 1 |
| python-telegram-bot__python-telegram-bot-4617 | 1,525 | 1 |
| python-telegram-bot__python-telegram-bot-4626 | 72 | 1 |
| python-telegram-bot__python-telegram-bot-4673 | 333 | 4 |
| run-llama__llama_deploy-330 | 128 | 2 |
| run-llama__llama_deploy-356 | 27 | 1 |
| urllib3__urllib3-3527 | 27 | 3 |

</details>

## Limitations

- **The features are heuristics.**
  - "Names a gold file" can miss an indirect reference.
  - "Names a gold function" can match a common word used as a function name, even with the 4-character minimum.
  - Functions are counted from hunk headers, so a change at module level counts no function.
- **Source lines include comments and docstrings changed in `.py` files.**
