# Sample pool

The pool for sampling patch pairs: one CSV per patch class from [part 3](../../3_patches/README.md), covering the
274 gold-passing tasks and their three pairs (gold × mini, gold × ami, mini × ami).

## How to run

```bash
python main_experiment/task_agent_sampling/4_samples/sample_pool/build_sample_pool.py      # from the repository root
```

The script makes every CSV and plot in this folder. It reads part 3's `tables/pairs.csv` and `tables/tasks_groups.csv`,
so rerun it whenever part 3 changes. It needs pandas and matplotlib.

| Output | Content |
|---|---|
| `<class>.csv` (6 files) | one file per patch class: the tasks with a pair of that class, and which patches form it |
| `all_tasks_by_classes.csv` | all 274 tasks: the class of each of the three pairs and the groups of identical patches |
| `figures/pool_sizes.png` | pairs and tasks per class, and whether the class goes to differential test generation |
| `figures/identical_groups.png` | tasks per group of identical patches |

## Files per class

| File | Class | Tasks | Pairs | Differential test generation |
|---|---|---|---|---|
| [`exact.csv`](exact.csv) | exact | 12 | 12 | no: same code |
| [`type1.csv`](type1.csv) | Type-1 | 54 | 60 | no: same code without comments and layout |
| [`same_change_other_place.csv`](same_change_other_place.csv) | same change, other place | 4 | 7 | yes |
| [`type2.csv`](type2.csv) | Type-2 | 8 | 11 | yes |
| [`different.csv`](different.csv) | different | 262 | 714 | yes |
| [`empty_patch.csv`](empty_patch.csv) | empty patch | 9 | 18 | no: one side is the unchanged repository |

The class "no code change" has no pairs, so it has no file.

![Pool sizes](figures/pool_sizes.png)

*How to read:* one bar per class. The left panel counts pairs (822 = 274 tasks × 3 pairs); the right panel counts
tasks with at least one pair of the class, so a task can be counted in several classes. Blue classes go to
differential test generation, grey ones do not.

- **Excluded from differential test generation (90 pairs):**
  - Exact and Type-1 pairs cannot behave differently.
  - Empty-patch pairs would only test "fix vs no fix", which the benchmark's FAIL_TO_PASS tests already do.
- **Kept (732 pairs):** same change in another place, Type-2 and different.
- **Near misses first:** the 18 pairs in "same change, other place" and Type-2 are few, and a single token or place
  decides some of their outcomes (see [part 3 examples](../../3_patches/examples.md)).

### How to read a class file

Each row is a task, with the columns `task_id`, `gold`, `mini` and `ami`. A patch's cell names the other patch or
patches it forms a pair of this class with. An empty cell means the patch is in no pair of this class.

| task_id | gold | mini | ami | Meaning |
|---|---|---|---|---|
| conan-io__conan-17366 (type2.csv) | ami | | gold | gold × ami is Type-2 |
| aws-cloudformation__cfn-lint-3821 (type1.csv) | | ami | mini | mini × ami is Type-1 |
| aiogram__aiogram-1594 (different.csv) | mini ami | gold ami | gold mini | all three pairs are different |
| conan-io__conan-17538 (empty_patch.csv) | ami | ami | gold mini | ami's patch is empty, so gold × ami and mini × ami are empty-patch pairs |

A task can appear in more than one file, because its three pairs can fall into different classes. For example, a
task whose gold × ami pair is Type-1 shows up in `type1.csv` (gold and ami) and in `different.csv` (gold × mini and
mini × ami).

## All tasks in one table

[`all_tasks_by_classes.csv`](all_tasks_by_classes.csv) has all 274 tasks: the class of each pair (`gold_x_mini`,
`gold_x_ami`, `mini_x_ami`) and `identical_groups`, the patches that are identical (exact or Type-1).

| task_id | gold_x_mini | gold_x_ami | mini_x_ami | identical_groups |
|---|---|---|---|---|
| matplotlib__matplotlib-29285 | same change, other place | same change, other place | exact | {mini, ami} {gold} |
| conan-io__conan-17366 | different | Type-2 | different | all different |

![Identical groups](figures/identical_groups.png)

*How to read:* one bar per value of `identical_groups`, as task counts and shares of the 274 tasks. Patches in the
same braces are identical. For example, `{gold, ami} {mini}` means ami's patch is identical to gold's and mini's
patch differs. In 214 tasks (78%), no two patches are identical. In 60 tasks, at least one pair is identical and
needs no differential test generation.

The outcome category of a task (both pass, mini only, ami only, both fail) is in
[`2_agents/tables/tasks_agents.csv`](../../2_agents/tables/tasks_agents.csv).
