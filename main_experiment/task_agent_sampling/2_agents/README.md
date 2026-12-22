# Part 2: the agents

mini-SWE-agent (`openai/gpt-6.1-sol`) and ami-agent (v0.7.0, Claude Opus 4.6) on the **274 tasks whose gold patch
passes on our server**, as in part 1.

| Source | What is used |
|---|---|
| [`patches_after_evaluation.csv`](../../data_preparation/patches_after_evaluation.csv) | results: mini-SWE-agent, ami-agent final (our server) |
| dataset | gold patches |
| `preds.json` | mini-SWE-agent's patches |
| ami-agent's published patches | normalized as evaluated (stripped context restored, test-file changes that clash with `test_patch` dropped) |
| [`../1_tasks/tables/tasks.csv`](../1_tasks/tables/tasks.csv) | task features (run part 1 first) |

Every task falls into one category: **both pass**, **mini only**, **ami only** or **both fail**. ami-agent's 9 empty
patches count as failures.

```bash
python main_experiment/task_agent_sampling/2_agents/analyse_agents.py      # from the repository root
```

## Outputs

| Table | Content |
|---|---|
| [`tasks_agents.csv`](tables/tasks_agents.csv) | per task: part 1 features, results, category, mini–ami similarity |
| [`patches.csv`](tables/patches.csv) | per task and patch (gold, mini, ami): size, files, overlap with gold |
| [`T1_categories.csv`](tables/T1_categories.csv) | the four categories |
| [`T2_agreement.csv`](tables/T2_agreement.csv), [`T2_rates.csv`](tables/T2_rates.csv) | mini × ami table, resolution rates with 95% intervals, McNemar test |
| [`T3_repositories.csv`](tables/T3_repositories.csv) | per repository: rates and categories |
| [`T4_category_features.csv`](tables/T4_category_features.csv) | task features by category (Kruskal–Wallis / χ²) |
| [`T5_category_by_fix_size.csv`](tables/T5_category_by_fix_size.csv) | category × size band of the gold fix |
| [`T6_resolution_by_fix_size.csv`](tables/T6_resolution_by_fix_size.csv) | resolution rate per size band, with 95% intervals |
| [`T7_patch_profiles.csv`](tables/T7_patch_profiles.csv) | patch profiles per agent, resolved and not |
| [`T8_pair_similarity_by_category.csv`](tables/T8_pair_similarity_by_category.csv) | mini–ami, mini–gold and ami–gold similarity per category |

Similarity measures:
- **Line similarity:** the Jaccard index of the changed source lines (added or removed, whitespace stripped).
- **"Same lines as gold":** line similarity 1.
- **File similarity:** the Jaccard index of the changed source files.

## How to read the figures and tables

- **Colours:**
  - categories: green = both pass, purple = mini only, yellow = ami only, red = both fail;
  - agents: purple = mini-SWE-agent, yellow = ami-agent.
- **Rates and 95% intervals** (Wilson, 1927): a rate is the share of tasks resolved. The 95% interval (Wilson) is the range in which
  the true rate probably lies, given the number of tasks. With few tasks the interval is wide. When two agents'
  intervals overlap a lot, the difference may be chance.
- **Box plots (F4, F7)** (Tukey, 1977):
  - the box holds the middle half of the tasks (25th to 75th percentile), and the line in the box is the median;
  - the whiskers reach the furthest tasks within 1.5 box lengths;
  - dots beyond them are single unusual tasks.
- **Log scale:** an axis marked 10⁰, 10¹, 10² is logarithmic, with each step 10 times the previous one.
- **Jaccard similarity** (Jaccard, 1912): shared items divided by all items, from 0 to 1.
  - Of changed lines: 0 means no changed line in common, 1 means exactly the same changed lines, and 0.5 means half
    of all lines changed by either patch are changed by both.
  - Of files: the same, for changed source files.
- **p-values:**
  - McNemar (McNemar, 1947) compares the two agents on the same tasks, using only the tasks where they disagree (mini only against
    ami only).
  - Kruskal–Wallis (Kruskal & Wallis, 1952) asks whether a number (such as fix size) differs between the four
    categories; the χ² test (Pearson, 1900) asks the same for a share. All tests are computed with SciPy
    (Virtanen et al., 2020).
  - Below 0.05 is usually called significant. Values such as 10⁻⁷ mean a difference far beyond chance.

## Results

### Categories

![F1](figures/F1_categories.png)

*F1: the number of tasks in each category, with the share of the 274 in brackets.*

| Category | Tasks | Share | Repositories |
|---|---|---|---|
| both pass | 92 | 34% | 46 |
| mini only | 30 | 11% | 23 |
| ami only | 53 | 19% | 28 |
| both fail | 99 | 36% | 39 |

- **Rates:** ami-agent resolves 145 (52.9%, 95% CI 47–59%) and mini-SWE-agent 122 (44.5%, 39–50%).
- **The difference is significant:** McNemar exact p = 0.015, with 53 ami-only against 30 mini-only tasks.
- **Same outcome for both agents:** in 191 of 274 tasks (70%) both agents get the same result, either both resolve
  (92) or both fail (99). In the other 83 tasks exactly one of them resolves the task (30 mini only, 53 ami only).

  | | ami resolved | ami not resolved |
  |---|---|---|
  | **mini resolved** | 92 (both pass) | 30 (mini only) |
  | **mini not resolved** | 53 (ami only) | 99 (both fail) |
- **Empty patches:** 3 of ami-agent's empty patches fall in mini only and 6 in both fail.

### Fix size separates the categories

![F2](figures/F2_resolution_by_fix_size.png)

*F2: each point is the share of tasks an agent resolves within one size band of the gold fix (changed source lines);
n is the number of tasks in the band. The vertical bars are the 95% intervals. The 3 tasks without a `.py` change are
left out (too few).*

![F3](figures/F3_category_by_fix_size.png)

*F3: one bar per size band, split into the four categories; each bar adds up to 1 (all tasks of that band). Reading
down, green shrinks and red grows: the larger the fix, the more often both agents fail.*

| Gold fix (changed lines) | Tasks | mini | ami | both pass | mini only | ami only | both fail |
|---|---|---|---|---|---|---|---|
| 1–5 | 51 | 75% | 75% | 30 | 8 | 8 | 5 |
| 6–15 | 67 | 58% | 60% | 29 | 10 | 11 | 17 |
| 16–50 | 85 | 39% | 51% | 26 | 7 | 17 | 35 |
| 51–150 | 40 | 18% | 33% | 3 | 4 | 10 | 23 |
| >150 | 28 | 11% | 29% | 2 | 1 | 6 | 19 |

The 3 tasks without a `.py` change are left out of this table (both pass 2, ami only 1).

- **Both rates fall with fix size, but ami-agent's falls more slowly.** On small fixes (1–15 lines) the two are equal.
  The gap opens above 15 lines and reaches 18 points above 150. This is where most ami-only tasks come from: 33 of 53
  have fixes above 15 lines.
- **Each category has a typical fix size.** Medians are 8 changed lines for both pass, 13 for mini only, 26 for ami
  only and 42 for both fail.
  - The categories differ the same way in source files, hunks and FAIL_TO_PASS tests (all p < 10⁻⁷, T4, F4).
  - "Both pass" is mostly small fixes and "both fail" mostly large ones.
- **Sampling therefore has to control fix size within each category.** Otherwise a comparison between categories is
  mostly a comparison of fix sizes.

![F4](figures/F4_category_features.png)

*F4: box plots of four task features per category, all on log axes. The p-value in each title says whether the
feature differs between the four categories (Kruskal–Wallis). A box higher up means larger values in that category.*

All task features by category (T4); medians for numbers, shares for yes/no features:

| Feature | both pass | mini only | ami only | both fail | p |
|---|---|---|---|---|---|
| gold fix: changed source lines | 8 | 12.5 | 26 | 42 | < 0.001 |
| gold fix: source files | 1 | 1 | 1 | 2 | < 0.001 |
| gold fix: hunks | 2 | 2 | 3 | 5 | < 0.001 |
| FAIL_TO_PASS tests | 1 | 1 | 2 | 3 | < 0.001 |
| issue length (words) | 141.5 | 167 | 216 | 150 | 0.045 |
| hints length (words) | 20.5 | 53.5 | 68 | 66 | 0.086 |
| issue contains code | 72% | 60% | 72% | 71% | 0.65 |
| issue contains a traceback | 14% | 7% | 9% | 11% | 0.67 |
| issue names a gold file | 35% | 13% | 19% | 23% | 0.045 |
| issue names a gold function | 37% | 33% | 36% | 33% | 0.95 |
| has hints | 64% | 70% | 74% | 75% | 0.41 |

**The issue features barely separate the categories (T4):**
- **Code, traceback, gold function, hints:** whether the issue has code, a traceback, names a gold function or comes
  with hints does not differ (p 0.40–0.95).
- **Naming a gold file:** issues in "both pass" name a gold file more often, 35% against 13–23% elsewhere
  (p = 0.045).
- **Issue length:** issues in "ami only" are somewhat longer, median 216 words against 142–167 (p = 0.045).
- With four groups and many features, these two weak differences should not be over-read.

### Repositories

![F8](figures/F8_repositories.png)

*F8: one row per repository with 5 or more tasks (task count in brackets). The two dots are each agent's share of
resolved tasks, and the grey line shows the gap between them. Where only one dot is visible, both agents have the same
rate.*

Rates differ a lot by repository (T3):

- **ami-agent ahead:** cfn-lint (ami 69%, mini 42%) and conan (48% against 31%).
- **mini-SWE-agent ahead:** pvlib (86% against 57%) and sphinx (17% against 0%).
- **Both low:** reflex (25% each), pdm (29% each) and instructlab (27% and 36%).

The large repositories fill single categories. conan alone has 11 both-fail and 9 ami-only tasks. cfn-lint has
10 both-pass and 8 ami-only tasks. A cap per repository and category keeps them from dominating a stratum.

### The patches

![F5](figures/F5_patch_size_vs_gold.png)

*F5: one point per task; empty patches are left out. x is the size of the gold fix and y the size of the agent's
patch, both in changed source lines on log axes. Coloured dots are resolved tasks and grey crosses unresolved ones.
Points on the dashed line have the same size as gold, and points below it are smaller. The title gives the median of
agent size ÷ gold size.*

![F6](figures/F6_localization.png)

*F6: shares of non-empty patches, from 0 to 1, for each agent, split into resolved (dark) and not resolved (light).
"Touches a gold file" means the patch changes at least one source file of the gold fix. "Covers all gold files"
means it changes every one of them. "Changes source files the gold fix does not" means it also edits other files.*

| | gold | mini | ami |
|---|---|---|---|
| median changed source lines | 20 | 11 | 8 |
| median size relative to gold | – | 0.69 | 0.57 |
| resolved: median size relative to gold | – | 1.00 | 0.95 |
| not resolved: median size relative to gold | – | 0.42 | 0.25 |
| touches a gold file (all / resolved / not) | – | 89% / 97% / 82% | 90% / 97% / 83% |
| covers all gold files (resolved / not) | – | 88% / 47% | 82% / 46% |
| changes files the gold fix does not (resolved / not) | – | 5% / 26% | 3% / 20% |
| same changed lines as gold | – | 12 | **40** |

**Patch size:**
- **Too-small patches fail.** Resolved patches are about as large as the gold fix, while unresolved ones are much
  smaller.
- 55% of mini-SWE-agent's and 70% of ami-agent's unresolved patches are less than half the gold fix.

**Localization:**
- **Both agents almost always reach the right files**, touching a gold file in about 90% of tasks.
- **Failing patches miss part of the fix.** They cover all gold files in only about half the tasks, and change
  files outside the gold fix four to six times as often as resolved patches.

**Similarity to gold:**
- **ami-agent's patches are often gold's.** In 40 tasks its changed lines are exactly the gold fix's (27 both pass,
  13 ami only), and in 45 its line similarity to gold is at least 0.9. That is close to a third of its 145
  resolutions.
- mini-SWE-agent matches gold exactly in 12 tasks (11 both pass, 1 mini only).
- 25 of ami-agent's 40 gold-identical tasks have hints. ami-agent saw the hints; mini-SWE-agent did not.
- The issues date from October 2024 to March 2025, so the fixes may also have been in the model's training data.
  Either way, part of ami-agent's lead may come from reproducing the merged fix.

### How similar the two agents' patches are

![F7](figures/F7_similarity.png)

*F7: box plots of the Jaccard similarity of changed source lines (0 = nothing in common, 1 = the same lines), per
category. Left: mini vs gold, middle: ami vs gold, right: mini vs ami. A box near 0 means the two patches change
different lines, even if they edit the same files.*

Median line similarity (T8):

| Category | mini–ami | mini–gold | ami–gold | mini = ami (same lines) |
|---|---|---|---|---|
| both pass | 0.30 | 0.23 | 0.38 | 14 |
| mini only | 0.05 | 0.13 | 0.06 | 1 |
| ami only | 0.02 | 0.02 | **0.56** | 0 |
| both fail | 0.04 | 0.04 | 0.04 | 2 |

- **Outside "both pass", the two agents' patches share almost no changed lines** (median 0.02–0.05). They still edit
  the same files in most tasks: median file similarity is 0.9–1.0, except 0.5 in "both fail".
- **In "ami only", ami-agent's patch is close to gold** (median 0.56; ≥ 0.9 in 17 of 53 tasks), and mini-SWE-agent's
  is not (0.02).
- **In "both pass", 14 mini–ami pairs have the same changed lines.**

## What this means for sampling

1. **Fix size is the confound.** Stratify every category by the size bands of the gold fix (T5), and compare
   categories within a band.
   - Large fixes are rare in "both pass": 5 tasks above 50 lines.
   - Small fixes are rare in "both fail": 5 tasks of 1–5 lines.
   - The bands that all four categories fill well are 6–15 and 16–50 lines.
2. **Repositories:** cap tasks per repository and category; conan and cfn-lint fill whole strata.
3. **Patches identical to gold** (40 ami-agent, 12 mini-SWE-agent) and **identical mini–ami pairs** (17) are
   equivalent at the code level (CPE L0). They need no differential test generation: we can mark them now, and decide in the
   analysis whether to keep them as controls or drop them.
4. **Fix leakage:** ami-agent's similarity to gold in "ami only" suggests that some of its wins come from reproducing
   the merged fix. Record the similarity to gold for every sampled pair.

## Limitations

- **Similarity is measured on changed source lines.** It ignores formatting and order. Two patches with different
  lines can still behave the same, and patches with similar lines can behave differently. Differential test
  generation decides that.
- **The two agents had different conditions:** ami-agent saw the failing-test names and hints, mini-SWE-agent did not.
- **Each agent made one attempt per task,** and each result is a single evaluation.

## References for the methods

- Jaccard, P. (1912). The distribution of the flora in the alpine zone. *New Phytologist*, 11(2), 37–50.
  https://doi.org/10.1111/j.1469-8137.1912.tb05611.x (Jaccard similarity)
- Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. *Journal of the American
  Statistical Association*, 47(260), 583–621. https://doi.org/10.1080/01621459.1952.10483441
- McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages.
  *Psychometrika*, 12(2), 153–157. https://doi.org/10.1007/BF02295996
- Pearson, K. (1900). On the criterion that a given system of deviations from the probable in the case of a correlated
  system of variables is such that it can be reasonably supposed to have arisen from random sampling. *Philosophical
  Magazine*, 50(302), 157–175. https://doi.org/10.1080/14786440009463897 (χ² test)
- Tukey, J. W. (1977). *Exploratory Data Analysis*. Addison-Wesley. (box plots)
- Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the
  American Statistical Association*, 22(158), 209–212. https://doi.org/10.1080/01621459.1927.10502953 (95% interval)
- Virtanen, P., et al. (2020). SciPy 1.0: fundamental algorithms for scientific computing in Python. *Nature
  Methods*, 17, 261–272. https://doi.org/10.1038/s41592-019-0686-2 (implementation of the tests)
