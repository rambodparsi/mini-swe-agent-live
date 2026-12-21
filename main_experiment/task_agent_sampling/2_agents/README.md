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

## Results

### Categories

![F1](figures/F1_categories.png)

| Category | Tasks | Share | Repositories |
|---|---|---|---|
| both pass | 92 | 34% | 46 |
| mini only | 30 | 11% | 23 |
| ami only | 53 | 19% | 28 |
| both fail | 99 | 36% | 39 |

- **Rates:** ami-agent resolves 145 (52.9%, 95% CI 47–59%) and mini-SWE-agent 122 (44.5%, 39–50%).
- **The difference is significant:** McNemar exact p = 0.015, with 53 ami-only against 30 mini-only tasks.
- **Agreement:** the two agree on 191 of 274 tasks (70%).
- **Empty patches:** 3 of ami-agent's empty patches fall in mini only and 6 in both fail.

### Fix size separates the categories

![F2](figures/F2_resolution_by_fix_size.png)

![F3](figures/F3_category_by_fix_size.png)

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

**The issue features barely separate the categories (T4):**
- **Code, traceback, gold function, hints:** whether the issue has code, a traceback, names a gold function or comes
  with hints does not differ (p 0.40–0.95).
- **Naming a gold file:** issues in "both pass" name a gold file more often, 35% against 13–23% elsewhere
  (p = 0.045).
- **Issue length:** issues in "ami only" are somewhat longer, median 216 words against 142–167 (p = 0.045).
- With four groups and many features, these two weak differences should not be over-read.

### Repositories

![F8](figures/F8_repositories.png)

Rates differ a lot by repository (T3):

- **ami-agent ahead:** cfn-lint (ami 69%, mini 42%) and conan (48% against 31%).
- **mini-SWE-agent ahead:** pvlib (86% against 57%) and sphinx (17% against 0%).
- **Both low:** reflex (25% each), pdm (29% each) and instructlab (27% and 36%).

The large repositories fill single categories. conan alone has 11 both-fail and 9 ami-only tasks. cfn-lint has
10 both-pass and 8 ami-only tasks. A cap per repository and category keeps them from dominating a stratum.

### The patches

![F5](figures/F5_patch_size_vs_gold.png)

![F6](figures/F6_localization.png)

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
   equivalent at the code level (CPE L0). They need no differential tests: we can mark them now, and decide in the
   analysis whether to keep them as controls or drop them.
4. **Fix leakage:** ami-agent's similarity to gold in "ami only" suggests that some of its wins come from reproducing
   the merged fix. Record the similarity to gold for every sampled pair.

## Limitations

- **Similarity is measured on changed source lines.** It ignores formatting and order. Two patches with different
  lines can still behave the same, and patches with similar lines can behave differently. The differential tests
  decide that.
- **The two agents had different conditions:** ami-agent saw the failing-test names and hints, mini-SWE-agent did not.
- **Each agent made one attempt per task,** and each result is a single evaluation.
