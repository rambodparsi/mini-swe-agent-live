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

## Results

### Overview

![F1](figures/F1_overview.png)

The gold patch passes on 274 of the 300 tasks (91%). On these 274 tasks, mini-SWE-agent resolves 122 (44.5%) and
ami-agent 145 (52.9%, final result on our server).

### Repositories and time

![F2](figures/F2_repositories.png)

- **Repositories:** the 274 tasks come from 66 repositories.
  - **Two repositories dominate:** conan (29) and cfn-lint (26), together 20% of the tasks.
  - **Most are small:** 34 repositories have at most 2 tasks, and 20 have only one.
  - Any sample needs a cap per repository, or conan and cfn-lint will dominate it.
- **Time:** every month from October 2024 to March 2025 has exactly 50 tasks
  ([F3](figures/F3_months.png), T3). After removing tasks where gold fails, each month keeps 40–49 of them.
- **Where gold fails:** the 26 failing tasks cluster in a few repositories (T7):
  - smolagents 4 of 4; kedro, privacyidea, xarray, PyPSA and python-telegram-bot 3 each; llama_deploy 2.
  - These tasks need things our server does not provide, such as network access.

### Size of the issue, the fix and the tests

![F4](figures/F4_distributions.png)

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

![F7](figures/F7_correlations.png)

- **The measures of fix size move together.** Changed lines, files, hunks and functions all correlate at Spearman ρ
  0.58–0.85. One of them (changed lines) is enough to describe fix size.
- **More code, more tests:** the number of FAIL_TO_PASS tests rises moderately with fix size (ρ ≈ 0.37).
- **Issue length says nothing about fix size** (ρ = 0.01). A long issue is not a big fix. Issue length goes a little
  with hint length (ρ = 0.19).
- **PASS_TO_PASS count** is a property of the repository's test suite, not of the task. It does not correlate with
  anything here.

### Do the 26 tasks whose gold fails differ?

Hardly (T4).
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

## Limitations

- **The features are heuristics.**
  - "Names a gold file" can miss an indirect reference.
  - "Names a gold function" can match a common word used as a function name, even with the 4-character minimum.
  - Functions are counted from hunk headers, so a change at module level counts no function.
- **Source lines include comments and docstrings changed in `.py` files.**
