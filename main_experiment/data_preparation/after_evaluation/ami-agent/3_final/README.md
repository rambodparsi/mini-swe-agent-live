# Step 3: final ami-agent results on our server

Built by [`build_final_ami_results.py`](../../../build_final_ami_results.py) from the step 2 run of `ami_problem_tasks`:

```bash
python main_experiment/data_preparation/build_final_ami_results.py \
    main_experiment/data_preparation/after_evaluation/ami-agent/2_swe_patch_evaluator/ami_problem_tasks/20261219-194651 \
    main_experiment/data_preparation/after_evaluation/ami-agent/2_swe_patch_evaluator/ami_conan_timeouts/20261220-020210
```

A later run replaces an earlier one for the tasks it contains.

| File | Content |
|---|---|
| `results.json` | final results in the official format |
| `outcomes.csv` | per task: source (step 1 or step 2), normalization, resolved, reason, step 1 and leaderboard results |
| `summary.json` | totals, the 92 changed tasks before and after, and any control task that differs from step 1 |

The 92 tasks whose patch normalization changes take their result from step 2. The other 208 keep their step 1 result.
The script stops if the step 2 run lacks any of the 92 tasks.

**Result: 145/300 resolved** (leaderboard 189, first server run 132). Details: [`../../README.md`](../../README.md),
step 3.
