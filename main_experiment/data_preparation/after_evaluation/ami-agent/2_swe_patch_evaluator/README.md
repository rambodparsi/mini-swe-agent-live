# Step 2: ami-agent problem tasks with the swe-patch-evaluator

Run folders of the [`swe-patch-evaluator`](../../../../../swe-patch-evaluator/README.md) go here, one per run:
`<run_name>/<UTC timestamp>/`. `runs.jsonl` lists all runs.

| Config | Tasks |
|---|---|
| [`ami_pilot.yaml`](../../../../../swe-patch-evaluator/configs/ami_pilot.yaml) | 10: 3 repaired, 3 with test files dropped, 4 unchanged controls |
| [`ami_problem_tasks.yaml`](../../../../../swe-patch-evaluator/configs/ami_problem_tasks.yaml) | 112: the 92 tasks whose patch normalization changes + 20 unchanged controls |
| [`ami_conan_timeouts.yaml`](../../../../../swe-patch-evaluator/configs/ami_conan_timeouts.yaml) | 8 conan tasks that timed out in `ami_problem_tasks` (4 workers, 300 min) |

| Run | Tasks | Resolved | Notes |
|---|---|---|---|
| `ami_pilot/20261219-184556` | 10 | 6 | controls identical to step 1 |
| `ami_problem_tasks/20261219-194651` | 112 | 52 | controls identical to step 1; 8 conan timeouts |
| `ami_conan_timeouts/20261220-020210` | 8 | 7 | 4 newly resolved, 3 as in step 1 |

From the repository root:

```bash
swe-patch-evaluator run swe-patch-evaluator/configs/ami_problem_tasks.yaml
swe-patch-evaluator history main_experiment/data_preparation/after_evaluation/ami-agent/2_swe_patch_evaluator
```

The configs compare each run with step 1's `results.json`, which stays on the server at
`main_experiment/data_preparation/before_evaluation/ami_eval_input/eval/results.json`. The same file is in
[`../1_first_server_run/results.json`](../1_first_server_run/results.json).

Results and findings: [`../../README.md`](../../README.md), step 2.
