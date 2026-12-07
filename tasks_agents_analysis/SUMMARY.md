# Summary: tasks, agents and tasks × agents on SWE-bench-Live lite

This is the written summary of the 34 analyses in this folder. Each claim points to the analysis that supports it
(for example **[3.6]**); open that folder's `README.md` for the method, all numbers and the tables. The figures shown
here are taken from the analysis folders. Every number was produced by
`python -m minilab.scripts.tasks_agents_analysis` (run on our server and reproduced elsewhere with identical numbers).

## Contents

1. [Setup](#1-setup)
2. [Main findings](#2-main-findings)
3. [Level 1: Tasks](#3-level-1-tasks)
4. [Level 2: Agents](#4-level-2-agents)
5. [Level 3: Tasks × agents](#5-level-3-tasks--agents)
6. [How the levels fit together](#6-how-the-levels-fit-together)
7. [Limits of this study](#7-limits-of-this-study)
8. [What this means and next steps](#8-what-this-means-and-next-steps)
9. [All analyses](#9-all-analyses)

---

## 1. Setup

**Benchmark.** SWE-bench-Live lite (Zhang et al. 2025): 300 real GitHub issues from 70 Python repositories, created
between October 2024 and March 2025, each with a Docker image, a reference ("gold") fix and the tests that decide
whether a fix is correct. A task is *resolved* when every fail-to-pass (F2P) test passes and no pass-to-pass (P2P)
test breaks.

**Agents.**

| Agent | Model | Where the results come from |
|---|---|---|
| mini-SWE-agent (this repository) | GPT-6.1-sol | our run, evaluated on our server; step limit 100, cost limit $2, no network in the container |
| ami-agent | Claude Opus 4.6 | its SWE-bench-Live leaderboard submission |
| TianxiCode | DeepSeek-Flash | its SWE-bench-Live leaderboard submission |

**Task features.** Scripted measures of the issue text and the gold fix (`task_analysis/T1`–`T5`), plus six labels
by GPT-5.1 using published schemes: clarity (SWE-bench Verified Q1.1), description quality, solution in the
description and location at file, function and line (Agentless §6.1), and task type (SWE-PolyBench classes).

**Denominators.** The gold fix itself fails on our server for 26 tasks **[1.10]**. Level 1 uses all 300 tasks;
Level 2 reports resolve rates on all 300 and on the 274 gold-passing tasks; Level 3 uses the 274 gold-passing tasks,
with all 300 as a robustness check **[3.11]**.

---

## 2. Main findings

1. **Fix size decides success; issue clarity does not.** Once fix size and test count are held fixed, clarity has no
   effect for any agent (odds ratios 0.79–1.27, all p > 0.4) **[3.2]**, and specification changes success by at most
   7 points within any kind of task, while fix size changes it by up to 47 points **[3.4]**.
2. **mini-SWE-agent is the most size-sensitive agent.** Its odds of success fall to 0.63× per doubling of the fix,
   against 0.96× (ami-agent) and 0.78× (TianxiCode); the agents' slopes differ significantly (p = 0.0004). Predicted
   success for a 500-line fix: 8% for mini-SWE-agent vs 53% and 60% for the others **[3.3]**.
3. **The reason is that mini-SWE-agent stops early by its own decision.** Its median effort grows only from 10 to 12
   model calls between the smallest and largest fixes, while ami-agent and TianxiCode double theirs **[3.6]**. It is
   never cut off: every run ends with the agent's own submit, the longest after 39 of 100 allowed calls **[2.9]**.
4. **Stopping early leaves files out.** With 3 Python files to change, mini-SWE-agent changes all of them in 5% of
   tasks **[3.7]**; on the largest fixes 67% of its failures miss a file the fix needed **[3.9]**. Naming the file in
   the issue does not help (64% → 68%, p = 0.57) **[3.7]**.
5. **TianxiCode's strong result is partly not skill.** Its patch is identical, line for line, to the human fix in 44%
   of tasks, also when the issue contains no solution (59% near-identical there) **[2.5, 3.8]**; it ran with network
   access. Task features predict its success worst (AUC 0.59 vs 0.76 for mini-SWE-agent) **[3.12]**.
6. **The agents did not run under the same conditions.** ami-agent saw the names of the failing tests in 97% of tasks
   and maintainer hints in 68%; the others saw neither **[1.2]**. Agent rankings therefore mix agent, model, prompt
   protocol and environment.
7. **All conclusions hold** without the two largest and most extreme repositories, on all 300 tasks, and when any
   single large repository is left out **[3.11]**.

---

## 3. Level 1: Tasks

*What the benchmark is made of and which task properties go together.* [Level overview](tasks_analysis/README.md)

### Composition and issues

- **300 tasks from 70 repositories**, 50 per month from Oct 2024 to Mar 2025. conan (30 tasks) and cfn-lint (26) hold
  19% of the benchmark; 21 repositories contribute a single task **[1.1]**.
- **197 bug fixes, 93 feature requests**, 6 refactorings and 4 other **[1.1]**.
- **Issues are short and seldom say where to change code:** median 151 words; 66% contain code, but only 14% a
  traceback; 29% name a file and 36% a function that the fix changes **[1.2]**.

![Dataset composition](tasks_analysis/1.1_dataset_composition/composition.png)

### Fixes and tests

- **The median gold fix changes 26 lines** (quartiles 10–67, maximum 1,526); 18% change more than 100 lines; 39% of
  fixes change one file, 39% two or three, **22% four or more** **[1.3]**.
- **Tests are narrow:** median 2 F2P tests, and 48% of tasks are decided by a single test. F2P count grows only
  weakly with fix size (ρ = 0.32) **[1.4]**.

### Specification (GPT-5.1 labels)

| Label | Result **[1.5]** |
|---|---|
| Clarity | 35% fully clear, 58% some gaps, 7% vague or unclear |
| Description quality | 52% reproducible example, 4% not enough information |
| Solution in the issue | 45% none, 37% partial, 15% complete, 3% misleading |
| Location | file named or in a trace in 24%; line not given in 79% |

Compared with SWE-bench Lite and SWE-bench, Live lite looks at least as well specified: exact patches in the issue
1.3% vs 4.3%, missing information 4.0% vs 10.0%, severe underspecification 7% vs 38% **[1.12]** (indicative: one
LLM annotator here, humans there).

### Which properties go together

- **Size measures cluster** (files–hunks–lines ρ = 0.59–0.80) **[1.7]**.
- **Clarity and size overlap weakly:** less clear issues need bigger fixes (ρ = 0.21); under-specified tasks are 2.5×
  more likely to be large **[1.7, 1.11]**.
- **Feature requests are bigger and vaguer** than bug reports: median fix 37 vs 20 lines, 84% vs 55% not fully clear,
  13% vs 73% with a reproduction **[1.8]**.
- **Clarity differs strongly by repository** (86% fully clear in keras, 0% in llama_deploy; p = 8×10⁻⁵), fix size
  does not **[1.9]**. Repository is therefore a confounder, and every Level 3 model clusters by repository.

### Tasks whose gold fix fails

26 gold fixes fail on our server, in 12 repositories (all tasks of smolagents, python-telegram-bot, geopandas,
urllib3). No task feature separates them, and ami-agent's leaderboard run still solves 15 of them, so the failures are
mostly our environment, not broken tasks **[1.10]**.

### The four kinds of task **[1.11]**

| | Small fix (≤ 26 lines) | Large fix (> 26 lines) |
|---|---|---|
| **Well specified** (clarity 0) | 70 | 35 |
| **Under-specified** (clarity ≥ 1) | 87 | 108 |

**Answer to Level 1.** The tasks differ most in fix size (three orders of magnitude). Clarity varies more between
repositories than between task kinds, and it goes with larger fixes, so clarity and size must be analysed together.

---

## 4. Level 2: Agents

*How the agents perform, how they fail and how they work.* [Level overview](agents_analysis/README.md)

### Performance

| | mini-SWE-agent | ami-agent | TianxiCode |
|---|---|---|---|
| Resolved, all 300 tasks **[2.1]** | 123 = 41.0% (35.6–46.6) | 189 = 63.0% (57.4–68.3) | 213 = 71.0% (65.6–75.8) |
| Resolved, 274 gold-passing **[2.1]** | 122 = **44.5%** (38.8–50.4) | 174 = **63.5%** (57.7–69.0) | 208 = **75.9%** (70.5–80.6) |
| Solved only by this agent **[2.2]** | 5 | 25 | 60 |

- **Every pair differs on the same tasks** (exact McNemar, Holm-corrected): mini vs ami 23 vs 75 discordant tasks
  (p = 3×10⁻⁷), mini vs Tianxi 24 vs 110 (p = 7×10⁻¹⁴), ami vs Tianxi 44 vs 78 (p = 0.003) **[2.3]**.
- **80 tasks are solved by all three, 257 of 274 (94%) by at least one, 17 by none** **[2.2]**.
- Among published lite entries (62–71%), our mini-SWE-agent run (41%) is 21–30 points lower **[2.12]**.

![Overlap of solved tasks](agents_analysis/2.2_overlap_of_solved_tasks/overlap.png)

### How they fail and what they write

| | mini-SWE-agent | ami-agent | TianxiCode | gold |
|---|---|---|---|---|
| Wrong patches / empty / errors (of 300) **[2.4]** | 177 / 0 / 0 | 99 / 9 / 3 | 87 / 0 / 0 | |
| Median changed lines **[2.5]** | 13.5 | 10 | 22 | 24 |
| Median size vs gold **[2.5]** | 0.61× | 0.59× | 1.00× | 1× |
| Identical to gold **[2.5]** | 2.6% | 10.2% | **44.2%** | |
| Edits test files **[2.5]** | 0% | 19.9% | 2.6% | |
| Touches all gold Python files **[2.6]** | 64.9% | 66.5% | 91.9% | |
| Resolved if all / some gold files touched **[2.6]** | 60% / 19% | 74% / 49% | 82% / 21% | |

- mini-SWE-agent and ami-agent write fixes **about 0.6× the size of the human fix**; 42–43% of their patches are
  under half the gold size **[2.5]**.
- When they edit a file it is usually a right one (precision 88–98%); the gap is **recall**: missing files **[2.6]**.
- 64 ami-agent runs hit its turn limit; 35 of them still resolved the task **[2.4]**.
- TianxiCode reproduces gold patches mostly in cfn-lint (20), conan (17), reflex (9) and matplotlib (8) **[2.5]**, yet
  resolves only 4% of cfn-lint tasks, which points to an evaluation problem in its submission **[2.11]**.

### Effort and cost

| | mini-SWE-agent | ami-agent | TianxiCode |
|---|---|---|---|
| Median steps (own unit) **[2.7]** | 11 model calls | 69.5 turns | 31 steps |
| Median wall time **[2.7]** | 2.9 min | 13.4 min | 3.7 min |
| Total cost **[2.7]** | $23.75 | $12,939.67 (own estimate) | $5.80 |
| Cost per resolved task **[2.7]** | $0.19 | $68.46 | $0.03 |
| Median steps, resolved vs failed **[2.8]** | 10 vs 12 | 65.5 vs 80.5 | 30 vs 36 |

- **mini-SWE-agent stops by choice:** all 300 runs end with its own submit; the longest used 39 of 100 calls and the
  most expensive $0.43 of $2 **[2.9]**.
- Failed runs are slightly longer for every agent **[2.8]**.

### By repository **[2.11]**

| Repository (gold-passing tasks) | mini | ami | Tianxi |
|---|---|---|---|
| conan (29) | 31% | 66% | **97%** |
| cfn-lint (26) | 42% | 85% | **4%** |
| haystack (16) | 44% | 56% | 100% |
| other 140 tasks | 47% | 65% | 79% |

**Answer to Level 2.** TianxiCode resolves most, then ami-agent, then mini-SWE-agent, and the differences are real.
mini-SWE-agent works briefly, writes small patches and misses files; it is not limited by its budget. TianxiCode's
results carry clear signs of leakage and an evaluation artefact; ami-agent had extra information in its prompt.

---

## 5. Level 3: Tasks × agents

*Which task properties make which agent succeed, and why.* [Level overview](tasks_agents_analysis/README.md)

### One feature at a time **[3.1]**

- **Fix size** (smallest → largest quartile): mini 72% → 18%, ami 78% → 49%, Tianxi 86% → 65%.
- **Clarity** (0 → 2–3): mini 55% → 18%, ami 67% → 53%, Tianxi 77% → 82%; significant only for mini.
- **F2P tests** (1 → 4+): mini 63% → 28%, ami 77% → 42%, Tianxi 75% → 76%.

![Success by feature](tasks_agents_analysis/3.1_success_by_feature/success_by_feature.png)

### All features together **[3.2]**

Odds ratios from one logistic regression per agent, repository-clustered 95% CIs (* p < 0.05):

| Feature | mini-SWE-agent | ami-agent | TianxiCode |
|---|---|---|---|
| fix lines (per doubling) | **0.63 (0.52–0.76) \*** | 0.96 (0.81–1.13) | **0.78 (0.64–0.94) \*** |
| ≥ 2 files | 0.98 (0.54–1.78) | **0.38 (0.21–0.70) \*** | 1.66 (0.84–3.29) |
| F2P tests (per doubling) | **0.75 (0.57–0.98) \*** | **0.67 (0.53–0.84) \*** | 1.12 (0.87–1.45) |
| clarity ≥ 1 | 0.79 (0.38–1.62) | 1.07 (0.65–1.77) | 1.27 (0.65–2.50) |
| solution in issue | 2.24 (0.89–5.62) | 2.25 (0.99–5.14) | 2.24 (0.54–9.18) |

Each agent has its own weakness: **fix size for mini-SWE-agent, multi-file and test-heavy tasks for ami-agent**, and
fix size (weaker) for TianxiCode. **Clarity has no independent effect** for any of them: mini-SWE-agent's raw clarity
pattern in 3.1 comes from size and tests.

### Agents differ in size sensitivity **[3.3]**

| Predicted success at | 1 line | 10 lines | 100 lines | 500 lines |
|---|---|---|---|---|
| mini-SWE-agent | 88% | 58% | 21% | **8%** |
| ami-agent | 76% | 68% | 60% | 53% |
| TianxiCode | 89% | 81% | 70% | 60% |

Agent × fix-size interaction: Wald χ²(2) = 15.8, p = 0.0004. The multi-file slope also differs (p = 0.0002); the
clarity slope does not (p = 0.6).

![Interaction](tasks_agents_analysis/3.3_agent_interactions/interaction.png)

### By kind of task **[3.4]**

| Kind of task | mini | ami | Tianxi |
|---|---|---|---|
| well specified / small fix (69) | 67% | 70% | 81% |
| under-specified / small fix (81) | 60% | 72% | 78% |
| well specified / large fix (30) | 27% | 60% | 67% |
| under-specified / large fix (94) | **20%** | 53% | 73% |

### What makes a task hard for everyone **[3.5]**

Tasks nobody solves (17) need a median **92-line** fix, 82% span several files and they have a median of 5 F2P
tests; tasks all three solve (80) need 10 lines. In an ordinal model, a task is solved by more agents when its fix is
smaller (OR 0.73 per doubling), it has fewer tests (0.76) and **its issue contains the solution (3.07, 1.51–6.25)**;
clarity has no effect (0.98).

### Why mini-SWE-agent fails on large fixes **[3.6, 3.7, 3.9]**

| | mini-SWE-agent | ami-agent | TianxiCode |
|---|---|---|---|
| Median steps, smallest → largest fixes **[3.6]** | 10 → 12 (×1.2) | 49 → 96 (×2.0) | 23 → 45.5 (×2.0) |
| Effort–size slope (95% CI) **[3.6]** | 0.07 (0.04–0.10) | 0.14 (0.06–0.22) | 0.17 (0.13–0.22) |
| Touches all gold files, 1 / 2 / 3 / 4+ files **[3.7]** | 91 / 51 / **5** / 7% | 94 / 40 / 19 / 8% | 98 / 87 / 86 / 76% |
| Failures that miss a gold file, Q1 → Q4 **[3.9]** | 21% → **67%** | 21% → 72% | 0% → 43% |

![Effort scaling](tasks_agents_analysis/3.6_effort_scaling/effort_scaling.png)

The chain is: mini-SWE-agent spends about the same few steps on every task **[3.6]**, is never stopped by its limits
**[2.9]**, so on multi-file fixes it changes the first file or two and submits **[3.7]**; on large tasks most of its
failures are therefore incomplete fixes rather than wrong logic **[3.9]**. Saying in the issue which file to change
does not help (64% → 68%) **[3.7]**: the problem is when it stops, not where it looks.

### Leakage and contamination checks **[3.8, 3.10, 3.12]**

- A complete solution in the issue helps every agent (mini 64% vs 48% with none); misleading solutions hurt
  (mini 0 of 9) **[3.8]**.
- **TianxiCode writes near-gold patches for 59% of tasks whose issue gives no solution**, against 2% (mini) and 13%
  (ami) **[3.8]**.
- No agent's success changes with the issue date (odds ratios 1.01–1.06 per 30 days, all p > 0.4) **[3.10]**; six
  months is too short to show contamination this way.
- Task features predict success well for mini-SWE-agent (AUC 0.76), less for ami-agent (0.69) and poorly for
  TianxiCode (0.59) **[3.12]**: TianxiCode's success depends on something other than the measured task properties.

### Robustness **[3.11]**

| Variant | mini fix-size OR | ami | Tianxi | interaction p |
|---|---|---|---|---|
| main: 274 gold-passing tasks | 0.63 | 0.96 | 0.78 | 0.0004 |
| without conan and cfn-lint | 0.60 | 0.92 | 0.75 | 0.003 |
| all 300 tasks | 0.65 | 0.93 | 0.81 | 0.0007 |
| leave one repository out (median of 10) | 0.63 | 0.96 | 0.78 | ≤ 0.002 |

**Answer to Level 3.** Success is governed by how much has to be changed, not by how well the issue is written. Each
agent has a characteristic weakness, and mini-SWE-agent's is the clearest and best explained: it does not scale its
effort to the task and submits incomplete multi-file fixes.

---

## 6. How the levels fit together

```
Level 1 (tasks)                     Level 2 (agents)                      Level 3 (tasks × agents)
fix size: heavy tail, 22% ≥ 4 files  mini: 11 steps, never at its limit    fix size → success (mini OR 0.63/doubling)
clarity: varies by repository        mini/ami: fixes ≈ 0.6× gold size      clarity: no effect once size is held fixed
issues rarely name the file          recall, not precision, is the gap     mini's effort flat (×1.2) → misses files
protocol differs between agents      Tianxi: 44% identical to gold         Tianxi: near-gold without solution (59%)
```

1. Level 1 shows that tasks differ mainly in size and that clarity overlaps with size, so the two must be separated.
2. Level 2 shows that mini-SWE-agent works briefly, writes undersized patches and leaves gold files untouched, while
   staying far below its budget.
3. Level 3 ties them together: size, not clarity, predicts failure; mini-SWE-agent's effort does not grow with size,
   which explains its missed files on multi-file tasks and its steep size effect.

---

## 7. Limits of this study

- **Protocol differences between agents** (test names and hints for ami-agent, network access for TianxiCode,
  different evaluation environments). Comparisons between agents are descriptive, not a controlled experiment.
- **TianxiCode's results are affected by leakage** (identical patches) and by an evaluation artefact on cfn-lint.
  Conclusions about it should be read with care; the conclusions about mini-SWE-agent do not depend on it **[3.11]**.
- **Labels from a single GPT-5.1 run**, not yet checked by hand; clarity effects in particular rest on them.
- **Step counts are not comparable across agents**; effort is compared only as growth within an agent.
- **One attempt per task** for every agent; run-to-run variation is not measured.
- **Per-task evaluator reports are not stored**, so "patch did not apply" and "tests failed" are counted together.
- **Gold files** are the Python files of the reference fix; an agent may solve a task with a different set of files.

---

## 8. What this means and next steps

**For mini-SWE-agent in this repository:**

- The main lever is **when the agent stops**, not more budget (it never uses it) and not better issues (clarity does
  not matter once size is held fixed). Candidates in the minilab module framework:
  - a **Planning** module that lists every place the change must reach before editing;
  - a **Testing / Review** step before submit that checks the plan was completed and runs the relevant tests;
  - a prompt rule against submitting before the change has been reproduced and verified.
- Success metrics to watch: effort–size slope **[3.6]**, complete localization on multi-file tasks **[3.7]**, and the
  share of missed-file failures on large fixes **[3.9]**.

**For the comparison:**

- Re-run the other agents (or mini-SWE-agent with hints and test names) under **one protocol** on our server to
  separate agent from protocol.
- Report TianxiCode separately from the others, and **exclude or flag patches identical to gold** in any ranking.
- Hand-check a sample of the GPT-5.1 labels (the 45-task sample in `task_analysis/label_sample.txt`).
- Run more than one attempt per task to measure run-to-run variation.

---

## 9. All analyses

| Level 1: Tasks | Level 2: Agents | Level 3: Tasks × agents |
|---|---|---|
| [1.1 Dataset composition](tasks_analysis/1.1_dataset_composition/README.md) | [2.1 Resolve rates](agents_analysis/2.1_resolve_rates/README.md) | [3.1 Success by feature](tasks_agents_analysis/3.1_success_by_feature/README.md) |
| [1.2 Issue text](tasks_analysis/1.2_issue_text/README.md) | [2.2 Overlap of solved tasks](agents_analysis/2.2_overlap_of_solved_tasks/README.md) | [3.2 Logistic regression](tasks_agents_analysis/3.2_logistic_regression/README.md) |
| [1.3 Fix size](tasks_analysis/1.3_fix_size/README.md) | [2.3 Paired tests](agents_analysis/2.3_paired_tests/README.md) | [3.3 Agent interactions](tasks_agents_analysis/3.3_agent_interactions/README.md) |
| [1.4 Tests](tasks_analysis/1.4_tests/README.md) | [2.4 Outcomes](agents_analysis/2.4_outcomes/README.md) | [3.4 Typology by agent](tasks_agents_analysis/3.4_typology_by_agent/README.md) |
| [1.5 LLM labels](tasks_analysis/1.5_llm_labels/README.md) | [2.5 Patches vs gold](agents_analysis/2.5_patches_vs_gold/README.md) | [3.5 Shared difficulty](tasks_agents_analysis/3.5_shared_difficulty/README.md) |
| [1.7 Feature correlations](tasks_analysis/1.7_feature_correlations/README.md) | [2.6 Localization](agents_analysis/2.6_localization/README.md) | [3.6 Effort scaling](tasks_agents_analysis/3.6_effort_scaling/README.md) |
| [1.8 Task type](tasks_analysis/1.8_task_type/README.md) | [2.7 Effort and cost](agents_analysis/2.7_effort_and_cost/README.md) | [3.7 Localization vs issue](tasks_agents_analysis/3.7_localization_vs_issue/README.md) |
| [1.9 Repositories](tasks_analysis/1.9_repositories/README.md) | [2.8 Effort vs outcome](agents_analysis/2.8_effort_vs_outcome/README.md) | [3.8 Solution in issue](tasks_agents_analysis/3.8_solution_in_issue/README.md) |
| [1.10 Gold failures](tasks_analysis/1.10_gold_failures/README.md) | [2.9 Termination](agents_analysis/2.9_termination/README.md) | [3.9 Failure types](tasks_agents_analysis/3.9_failure_types/README.md) |
| [1.11 Task typology](tasks_analysis/1.11_task_typology/README.md) | [2.11 Success by repository](agents_analysis/2.11_success_by_repository/README.md) | [3.10 Creation date](tasks_agents_analysis/3.10_creation_date/README.md) |
| [1.12 vs published](tasks_analysis/1.12_vs_published/README.md) | [2.12 Leaderboard comparison](agents_analysis/2.12_leaderboard_comparison/README.md) | [3.11 Robustness](tasks_agents_analysis/3.11_robustness/README.md) |
| | | [3.12 Prediction](tasks_agents_analysis/3.12_prediction/README.md) |

**References** (full list in each analysis): Zhang et al. 2025 (SWE-bench-Live); Jimenez et al. 2024 (SWE-bench);
Chowdhury et al. 2024 (SWE-bench Verified); Xia et al. 2024 (Agentless); Rashid et al. 2025 (SWE-PolyBench);
Aleithan et al. 2024 (SWE-Bench+); Wilson 1927; McNemar 1947; Holm 1979; Lex et al. 2014 (UpSet);
Cameron & Miller 2015 (cluster-robust inference); McCullagh 1980 (ordinal regression); Hanley & McNeil 1982 (AUC).
