# Sample selection process

The 274 gold-passing tasks are put into three outcome classes by the agents' results on our server, and each class
is described: its size, its gold fix size, its repositories, and how many of its patches are identical (from
[`sample_pool`](../sample_pool/README.md)).

| Outcome class | Meaning |
|---|---|
| **both pass** | mini-SWE-agent and ami-agent both pass |
| **one passes** | exactly one agent passes; `passing_agent` says which (mini or ami) |
| **none pass** | neither agent passes |

These are part 2's four categories with "mini only" and "ami only" merged into "one passes".

## How to run

```bash
python main_experiment/task_agent_sampling/4_samples/sample_selection_process/build_outcome_classes.py      # from the repository root
python main_experiment/task_agent_sampling/4_samples/sample_selection_process/filter_tasks.py
```

The two scripts make every CSV, table and plot in this folder; run them in this order. `build_outcome_classes.py`
reads `2_agents/tables/tasks_agents.csv` and
`4_samples/sample_pool/all_tasks_by_classes.csv`, so run the sample pool first if part 3 changed. It needs pandas and
matplotlib.

| Output | Content |
|---|---|
| `both_pass.csv`, `one_passes.csv`, `none_pass.csv` | the tasks of each outcome class |
| `all_tasks_by_outcome.csv` | all 274 tasks with their outcome class |
| `tables/T1_class_sizes.csv` | tasks per class; "one passes" split by agent |
| `tables/T2_fix_size.csv` | gold fix size per class (lines changed, source files, hunks): median and quartiles |
| `tables/T3_fix_size_bands.csv` | tasks per gold fix-size band and class |
| `tables/T4_repositories.csv` | tasks per repository and class |
| `tables/T5_pair_classes.csv` | part 3 pair classes per outcome class and pair type |
| `tables/T6_identical_groups.csv` | groups of identical patches per outcome class |
| `tables/T7_pairs_for_test_generation.csv` | pairs left for differential test generation, by the outcome of their two patches |
| `figures/F1` to `F5` | plots of T1, T3, T5, T6 and T7 |
| `filtered_tasks.csv` | the tasks left for sampling after the filters (`filter_tasks.py`) |
| `tables/T8_filters.csv` | tasks left after each filter, per outcome class (`filter_tasks.py`) |
| `figures/F6_filters.png` | the tasks left for sampling per outcome class (`filter_tasks.py`) |

### Columns of the task files

| Column | Meaning |
|---|---|
| `task_id`, `repo` | the task and its repository |
| `outcome_class` | both pass, one passes or none pass |
| `passing_agent` | `mini` or `ami` in "one passes", empty otherwise |
| `gold_result`, `mini_result`, `ami_result` | `pass` or `fail` on our server (gold always passes on these 274 tasks) |
| `gold_x_mini`, `gold_x_ami`, `mini_x_ami` | the part 3 class of each pair (exact, Type-1, same change other place, Type-2, different, empty patch) |
| `identical_groups` | patches that are identical (exact or Type-1), e.g. `{gold, ami} {mini}` |
| `gold_lines_changed`, `gold_source_files`, `gold_hunks`, `band` | size of the gold fix (from part 1) |

## Results

### F1: tasks per outcome class

![F1](figures/F1_class_sizes.png)

*How to read:* one bar per outcome class; the "one passes" bar is split by the agent that passes. Numbers are tasks
of the 274.

- **The three classes are about the same size:** 92 both pass (34%), 83 one passes (30%), 99 none pass (36%).
- **"One passes" leans to ami-agent:** ami alone passes 53 tasks and mini alone 30. A sample that treats "one passes"
  as one stratum will hold mostly ami wins unless the two are balanced.

### F2: size of the gold fix per outcome class

![F2](figures/F2_fix_size.png)

*How to read:* each bar is one class at 100%, split by the number of lines the gold patch changes (part 1's bands).
Numbers are percentages of the class.

| Group | Tasks | Gold lines changed, median (Q1–Q3) | Source files, median | Hunks, median |
|---|---|---|---|---|
| both pass | 92 | 8 (4–20) | 1 | 2 |
| one passes: mini | 30 | 12.5 (5–23) | 1 | 2 |
| one passes: ami | 53 | 26 (10–62) | 1 | 3 |
| none pass | 99 | 42 (20–95) | 2 | 5 |

- **Fix size grows from class to class.** The median gold fix is 8 lines when both agents pass and 42 when none
  does. Small fixes of 1–5 lines are 33% of "both pass" and 5% of "none pass"; fixes over 150 lines are 2% and 19%.
- **Inside "one passes", ami's wins are on larger fixes than mini's:** a median of 26 against 12.5 lines.
- **Fix size is the main confound of the classes**, as part 2 found. A comparison across classes should hold it
  fixed, for example by sampling within the same size bands.

### Repositories

The 274 tasks come from 66 repositories: 46 appear in "both pass", 42 in "one passes" and 39 in "none pass"
([`T4_repositories.csv`](tables/T4_repositories.csv)).

| Repository | Both pass | One passes | None pass | All |
|---|---|---|---|---|
| conan-io/conan | 5 | 13 | 11 | 29 |
| aws-cloudformation/cfn-lint | 10 | 9 | 7 | 26 |
| deepset-ai/haystack | 5 | 6 | 5 | 16 |
| matplotlib/matplotlib | 6 | 1 | 5 | 12 |
| reflex-dev/reflex | 1 | 4 | 7 | 12 |

Conan and cfn-lint hold 55 tasks (20%) between them, and conan is the largest repository in "one passes" (13 of 83).
A per-repository cap keeps them from filling a stratum.

### F3: how the two patches of each pair compare, per outcome class

![F3](figures/F3_pair_classes.png)

*How to read:* one panel per pair type, one bar per outcome class (the number in brackets is its tasks), split into
part 3's pair classes. Dark blue (exact) and blue (Type-1) are identical patches; grey is different; red is an empty
ami-agent patch.

- **Identical pairs sit almost only in "both pass":** 53 of the 72 identical pairs (9 gold × mini, 25 gold × ami,
  19 mini × ami).
- **In "one passes", the only identical pairs are with the passing agent:** ami's patch is gold's in 14 tasks and
  mini's in 2. mini × ami is never identical there, as one of them passes and the other fails.
- **In "none pass", nothing is identical to gold**, but mini and ami wrote the same wrong patch in 3 tasks
  (1 exact, 2 Type-1).
- **Empty patches** (all ami-agent's) are 3 tasks in "one passes" (mini passes) and 6 in "none pass".

### F4: which patches of a task are identical, per outcome class

![F4](figures/F4_identical_groups.png)

*How to read:* one bar per outcome class, split by the groups of identical patches in a task, as in
[`sample_pool`](../sample_pool/README.md). Patches in the same braces are identical; grey is "all different".

| Groups | Both pass | One passes | None pass | All |
|---|---|---|---|---|
| all different | 51 | 67 | 96 | 214 |
| {gold, ami} {mini} | 19 | 14 | 0 | 33 |
| {mini, ami} {gold} | 13 | 0 | 3 | 16 |
| {gold, mini, ami} | 6 | 0 | 0 | 6 |
| {gold, mini} {ami} | 3 | 2 | 0 | 5 |

- **41 of 92 "both pass" tasks (45%) have at least two identical patches**, against 16 of 83 in "one passes" and
  3 of 99 in "none pass".
- **14 of ami's 53 "one passes" wins (26%) are gold's fix**, against 2 of mini's 30.

### What this means for sampling

- **Stratify by outcome class.**
- **Balance mini and ami inside "one passes"** (30 against 53 tasks).
- **Hold fix size fixed across classes** (sample within the same size bands) and **cap tasks per repository**
  (conan, cfn-lint).
- **Leave out the 90 exact, Type-1 and empty-patch pairs**, and draw from the 732 pairs left.

## Filters before sampling

The tasks to sample from are those left after four filters, applied in this order by `filter_tasks.py`. The result
is [`filtered_tasks.csv`](filtered_tasks.csv): the columns of `all_tasks_by_outcome.csv` plus `ami_reason`, ami-agent's
evaluation result.

| Filter | Drops tasks where | Why |
|---|---|---|
| 1. all three patches identical | gold, mini and ami are all identical (exact or Type-1) | no pair of the task can behave differently, so it gives nothing to test. Tasks where only two patches are identical stay |
| 2. empty patch | ami-agent's patch is empty | one side of two pairs is the unchanged repository |
| 3. environment failure | ami-agent's evaluation failed because no tests ran or the patch did not apply | the failure says nothing about the fix; mini-SWE-agent's evaluation has no such errors |
| 4. no Python change | the gold patch changes no `.py` file | the fix changes only data files (all three are cfn-lint tasks; see the note below), so differential test generation has no Python function to target |

**Note on filter 4.** The three tasks it removes are all from cfn-lint:
- aws-cloudformation__cfn-lint-3767 (both pass);
- aws-cloudformation__cfn-lint-3779 (one passes, ami);
- aws-cloudformation__cfn-lint-3982 (both pass).

cfn-lint checks CloudFormation templates partly against JSON schemas that ship with the package as data files, under
`src/cfnlint/data/schemas/`. In these three tasks the bug was in the IAM policy schemas, so the gold patch edits only
those JSON files and no Python code:
- In cfn-lint-3767, the linter missed an invalid condition operator. Gold adds `"additionalProperties": false` to the
  `Condition` object in `iam/policy.json`.
- In cfn-lint-3779, that stricter schema rejected a valid operator, `StringEqualsIfExists`. Gold rewrites the
  `Condition` patterns in the same file.
- In cfn-lint-3982, duplicate statement ids (`Sid`) were not reported. Gold adds `"uniqueKeys": ["Sid"]` to
  `iam/policy_identity.json` and `iam/policy_resource.json`.

Differential test generation writes tests that call a changed Python function. These patches change no function,
only schema data, so they give the generator no target to test.

Fix size is not filtered: tasks of every size stay.

![F6](figures/F6_filters.png)

*How to read:* the grey bar is the class before the filters, the blue bar the tasks left for sampling.

| Step | Both pass | One passes (mini / ami) | None pass | All |
|---|---|---|---|---|
| all gold-passing tasks | 92 | 83 (30 / 53) | 99 | 274 |
| without all three patches identical | 86 | 83 (30 / 53) | 99 | 268 |
| without empty patch | 86 | 80 (27 / 53) | 93 | 259 |
| without environment failure | 86 | 79 (26 / 53) | 92 | 257 |
| without no Python change | 84 | 78 (26 / 52) | 92 | 254 |

- **254 tasks are left: 84 both pass, 78 one passes (26 mini, 52 ami) and 92 none pass**, from 43, 41 and 37
  repositories.
- **The filters remove few tasks (20 of 274)**, so the classes keep their shape. The median gold fix is still
  10 lines in "both pass", 19.5 in "one passes" and 40 in "none pass".
- **53 kept tasks have two identical patches** (33 `{gold, ami} {mini}`, 15 `{mini, ami} {gold}`,
  5 `{gold, mini} {ami}`). In these tasks the identical pair needs no differential test generation; the other two
  pairs do.
