# Step 2: ami-agent problem tasks with the swe-patch-evaluator

Run folders of the [`swe-patch-evaluator`](../../../../../swe-patch-evaluator/README.md) go here, one per run:
`<run_name>/<UTC timestamp>/`. `runs.jsonl` lists all runs.

| Config | Tasks |
|---|---|
| [`ami_pilot.yaml`](../../../../../swe-patch-evaluator/configs/ami_pilot.yaml) | 10: 3 repaired, 3 with test files dropped, 4 unchanged controls |
| [`ami_problem_tasks.yaml`](../../../../../swe-patch-evaluator/configs/ami_problem_tasks.yaml) | 112: the 92 tasks whose patch normalization changes + 20 unchanged controls |

From the repository root:

```bash
swe-patch-evaluator run swe-patch-evaluator/configs/ami_problem_tasks.yaml
swe-patch-evaluator history main_experiment/data_preparation/after_evaluation/ami-agent/2_swe_patch_evaluator
```

The configs compare each run with step 1's `results.json`, which stays on the server at
`main_experiment/data_preparation/before_evaluation/ami_eval_input/eval/results.json`. The same file is in
[`../1_first_server_run/results.json`](../1_first_server_run/results.json).

Results: pending (see [`../../README.md`](../../README.md), step 2).
