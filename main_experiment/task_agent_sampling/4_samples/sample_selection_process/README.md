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
```

The script makes every CSV, table and plot in this folder. It reads `2_agents/tables/tasks_agents.csv` and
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

### F5: pairs left for differential test generation

![F5](figures/F5_pairs_for_test_generation.png)

*How to read:* one bar per outcome class, counting the pairs that are left after exact, Type-1 and empty-patch pairs
are removed (in brackets: pairs left of all pairs in the class). Colours say whether both patches of a pair pass,
one passes, or both fail.

| Outcome class | Pairs left | Both patches pass | One passes, one fails | Both patches fail |
|---|---|---|---|---|
| both pass | 223 of 276 | 223 | 0 | 0 |
| one passes | 227 of 249 | 67 | 160 | 0 |
| none pass | 282 of 297 | 0 | 192 | 90 |
| **all** | **732 of 822** | **290** | **352** | **90** |

- **"Both pass" loses the most pairs (53 of 276)**, because most identical patches are there. It still has 223 pairs.
- **The outcome class decides what kind of pair can be sampled:**
  - two passing patches come from "both pass" and from gold × the passing agent in "one passes";
  - one passing and one failing patch come from "one passes" and from gold × agent in "none pass";
  - two failing patches come only from mini × ami in "none pass".
- **What a differential test means differs by kind.**
  - For two passing patches, a test that tells them apart finds a behaviour the benchmark tests miss.
  - For one passing and one failing patch, the benchmark tests already tell them apart, so these pairs check whether
    generated tests find a known difference.
  - For two failing patches, a test compares two wrong fixes.

### What this means for sampling

- **Stratify by outcome class and by kind of pair**, since the meaning of a differential test depends on both.
- **Balance mini and ami inside "one passes"** (30 against 53 tasks).
- **Hold fix size fixed across classes** (sample within the same size bands) and **cap tasks per repository**
  (conan, cfn-lint).
- **Leave out the 90 exact, Type-1 and empty-patch pairs**, and draw from the 732 pairs left.
