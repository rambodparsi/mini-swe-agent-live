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

To be written from the results of the run on our server.
