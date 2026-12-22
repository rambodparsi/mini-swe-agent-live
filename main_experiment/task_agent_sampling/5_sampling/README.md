# Part 5: sampling tasks for differential test generation

30 tasks are drawn from the 254 tasks left after the filters of
[`4_samples/sample_selection_process`](../4_samples/sample_selection_process/README.md): 10 per outcome class. Every
pair of patches of a drawn task (gold × mini, gold × ami, mini × ami) goes to differential test generation.

## Design

### Strata: outcome class

| Stratum | Pool | Sample |
|---|---|---|
| both pass | 84 | 10 |
| one passes: only mini passes | 26 | 5 |
| one passes: only ami passes | 52 | 5 |
| none pass | 92 | 10 |

Each outcome class gets the same number of tasks (equal allocation), because the aim is to compare the classes. In
"one passes", the two agents get 5 tasks each; otherwise ami's 52 tasks would dominate the class.

### Two task criteria inside each class

Both criteria are measured from the dataset and the gold patch; no LLM label is used.

| Criterion | Values | Measured as | Why it matters for differential test generation |
|---|---|---|---|
| **Fix scope** | one function / several functions | functions the gold patch changes: named in its hunk headers or defined in its changed lines (`gold_functions` from part 1; ≤ 1 = one function) | Test generation aims at one target function. A one-function fix gives a clear target; a fix across several functions leaves more places where two patches can differ and more for the generator to miss. Fix scope follows fix size closely (Spearman 0.81 with gold lines changed), so it also covers the fix-size difference between the classes. |
| **Benchmark test strength** | one test / several tests | the task's FAIL_TO_PASS tests (`f2p_tests`; 1 = one test) | How closely the benchmark checks the fix. With a single test, two passing patches have more room to behave differently, which is what differential testing looks for. Only weakly related to fix scope (Spearman 0.34). |

The two criteria give four cells per class.

### Allocation: the same mix in every class

Every class gets 5 one-function and 5 several-function tasks, and 5 one-test and 5 several-test tasks:

| Cell | Both pass | One passes: mini | One passes: ami | None pass |
|---|---|---|---|---|
| one function, one test | 3 | 2 | 1 | 3 |
| one function, several tests | 2 | 1 | 1 | 2 |
| several functions, one test | 2 | 1 | 1 | 2 |
| several functions, several tests | 3 | 1 | 2 | 3 |
| **total** | **10** | **5** | **5** | **10** |

The allocation is balanced, not proportional. The classes differ a lot in these criteria (several-function fixes are
46% of "both pass" and 83% of "none pass"). Giving every class the same mix means a difference between classes in
the test-generation results cannot come from fix scope or test strength; this is the same idea as matching in an
observational study. Because rare cells are over-represented, every sampled task has a weight (its cell's pool size
divided by the cell's sample size), to use if a result is generalized to a whole class.

### Selection inside a cell

1. **Random draw:** the tasks of each cell are put in a random order (one seed for the whole sample, recorded).
2. **One task per repository per class:** going down the random order, a task is skipped if its repository already
   has a task in the same class. Cells are filled from the smallest to the largest, so the scarce cells pick first.
3. **Short cells:** if a cell has fewer usable tasks than its target, the missing tasks are taken from the cell with
   the same fix scope and the other test strength, then from the other fix scope with the same test strength, then
   from the last cell. Every move is recorded.

There are no other constraints and no redraws: the seed gives the sample directly.

## How to run

```bash
python main_experiment/task_agent_sampling/5_sampling/sample_tasks.py              # seed 0
python main_experiment/task_agent_sampling/5_sampling/sample_tasks.py --seed 7     # another seed
```

Run from the repository root. It reads `4_samples/sample_selection_process/filtered_tasks.csv` and
`2_agents/tables/tasks_agents.csv`, and needs pandas, numpy, matplotlib and typer.

| Output | Content |
|---|---|
| `sample.csv` | the 30 tasks: stratum, cell, repository, criteria, fix size, pair classes, weight |
| `sample_instances.txt` | the 30 task ids, one per line, ready for a run |
| `tables/T1_pool_cells.csv` | tasks of the pool per stratum and cell |
| `tables/T2_allocation.csv` | per stratum and cell: pool, target, sampled, and tasks moved in from other cells |
| `tables/T2b_moves.csv` | tasks taken from another cell because a cell was short (empty if none) |
| `tables/T3_sample_vs_pool.csv` | per stratum, pool against sample: fix size, functions, tests, repositories |
| `figures/F1_cells.png` | pool and sample per cell and stratum |
| `figures/F2_fix_size.png` | gold lines changed of every pool task, with the sampled tasks marked |

## Results (seed 0)

The 30 tasks are in [`sample.csv`](sample.csv) and [`sample_instances.txt`](sample_instances.txt). Every cell got its
target number of tasks; no cell was short, so no task was moved
([`T2b_moves.csv`](tables/T2b_moves.csv) is empty).

### F1: pool and sample per cell

![F1](figures/F1_cells.png)

*How to read:* one panel per stratum, one bar per cell. Grey is the pool, blue the sample; "3 of 33" means 3 of the
cell's 33 pool tasks were drawn. Every class has the same mix of cells, whatever its pool looks like.

### F2: size of the gold fix

![F2](figures/F2_fix_size.png)

*How to read:* one dot per pool task, by the lines its gold patch changes (log scale); blue dots are the sampled tasks.

| Stratum | Gold lines changed, median (pool → sample) | One function, % (pool → sample) | One test, % (pool → sample) | Repositories in sample |
|---|---|---|---|---|
| both pass | 10 → 7.5 | 54 → 50 | 71 → 50 | 10 |
| one passes: mini | 13.5 → 10 | 50 → 60 | 58 → 60 | 5 |
| one passes: ami | 29 → 18 | 33 → 40 | 35 → 40 | 5 |
| none pass | 40 → 23 | 17 → 50 | 30 → 50 | 10 |

- **The balanced mix narrows the size gap between classes.** In the pool, the median gold fix of "none pass" is four
  times that of "both pass" (40 against 10 lines); in the sample it is three times (23 against 7.5). The gap does not
  close, because fix scope and fix size are related but not the same.
- **The largest fixes are not drawn:** the sample's largest fix is 217 lines (pool: 1,313). Very large fixes are rare
  in every cell, so a draw of 1–3 tasks per cell seldom reaches them.
- **Every task's weight** (its cell's pool size divided by its sample size) is in `sample.csv`: from 1 (the only mini
  task with one function and several tests) to 19 ("none pass", several functions and several tests).

### Pairs of the sample

The 30 tasks give 90 pairs. 8 of them are identical (1 exact, 7 Type-1) and need no differential test generation;
they can serve as negative controls. 6 pairs are Type-2 near misses. The other 76 are different.

| Stratum | Exact | Type-1 | Type-2 | Different |
|---|---|---|---|---|
| both pass | 1 | 4 | 2 | 23 |
| one passes: mini | 0 | 1 | 2 | 12 |
| one passes: ami | 0 | 2 | 1 | 12 |
| none pass | 0 | 0 | 1 | 29 |

- **Repositories:** 24 in all. Streamlink appears 3 times (one per class) and cfn-lint, dynaconf, PyBaMM and conan
  twice; within a class, no repository repeats.
- **Overlap with the earlier PatchDiff sample:** 2 tasks, wireservice/csvkit-1274 and pybamm-team/PyBaMM-4644, both in
  "both pass". Their earlier results give a check of the new test generation.
