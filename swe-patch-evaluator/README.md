# swe-patch-evaluator

Evaluates patches of SWE-bench-Live tasks in the tasks' Docker images, the same way as the official evaluator, with
three additions:

1. **Normalization** of each patch before evaluation (optional, recorded per task).
2. **An outcome reason** for every task, not only resolved or failed.
3. **Records** of every run: config, environment, tables, summary, comparison with a reference, and a run history.

It works for any submission in the usual format (`preds.json` = `{instance_id: {"model_patch": ...}}`) and for the
dataset's gold patches.

## How a task is evaluated

Step for step as SWE-bench-Live `evaluation/evaluation.py` at `afac77f`, which uses RepoLaunch at `c4b623d`:

1. Start the task's image (`docker_image`), 4 CPUs and 16 GB, `TERM=xterm-mono`, working directory `/testbed`.
2. `git apply --reject --whitespace=nowarn` the task's `test_patch`, then the patch.
3. In an interactive bash: `rebuild_cmds`, then `test_cmds` written to `run_test.sh` and run as
   `bash run_test.sh > testlog.out 2>&1` (timeout 150 min).
4. Parse `testlog.out` with the pytest parser and grade FAIL_TO_PASS / PASS_TO_PASS (code copied from the evaluator).

The difference: the exit code and output of both `git apply` calls are recorded. The official evaluator only prints a
warning, and a patch that does not apply is then tested as unchanged code.

Checked offline: the parser and grading reproduce the official `status.json`, `report.json` and `results.json` of the
first ami-agent run on our server for all 290 evaluated tasks.

## Normalization

| Rule | Config | What it does |
|---|---|---|
| Repair stripped context | `repair_stripped_context: true` | A hunk whose header declares more lines than it holds, short by the same number on the old and new side, lost trailing context lines to a whitespace strip. They are restored as blank context lines. `git apply` then checks them against the real file, so a wrong repair fails to apply; it is never silently accepted. |
| Drop test-file changes | `drop_test_files: overlapping` | Removes the patch's changes to files that `test_patch` also changes (SWE-bench resets these files before applying `test_patch`). |
| | `drop_test_files: all` | Removes every test file (the Stage 1 rule: `test/`, `tests/`, `testing/`, `test_*`, `*_test.py`, `conftest.py`). Note: the gold patch of fonttools-3726 adds test data files that its tests need, so `all` breaks that task. |
| | `drop_test_files: none` | Keeps test files. |

Neither rule changes a `+` or `-` line of the code. Each change is listed in `normalization.csv`, with hashes of the
original and the normalized patch. On ami-agent, the two rules change 92 patches (37 repaired, 54 with test files
dropped, 1 both); gold and mini-SWE-agent are unchanged.

## Install and run

From the repository root, in the venv that has Docker access:

```bash
pip install -e swe-patch-evaluator          # needs typer, rich, pyyaml (already in our venv)
swe-patch-evaluator run swe-patch-evaluator/configs/ami_pilot.yaml --dry-run   # normalize, check images; no Docker run
swe-patch-evaluator run swe-patch-evaluator/configs/ami_pilot.yaml             # 10 tasks
swe-patch-evaluator run swe-patch-evaluator/configs/ami_problem_tasks.yaml     # 112 tasks
swe-patch-evaluator history main_experiment/data_preparation/after_evaluation/ami-agent/2_swe_patch_evaluator
```

Tasks are started round-robin over repositories, so the tasks of one heavy repository (e.g. conan, whose tests run
the whole suite twice) do not all run at once. Options: `--tasks id1,id2` and `--workers N` override the config for
one run. Long runs: start them in `tmux`.

Start a new config from [`config_example.yaml`](config_example.yaml); every field is explained there.

## Outputs

Each run writes a new folder `<output_dir>/<run_name>/<UTC timestamp>/`:

| File | Content |
|---|---|
| `config.yaml` | the config as used |
| `run.json` | start, end, host, CPUs, Docker version, git commit, dataset and its checksum, counts |
| `normalization.csv` | per task: changed, restored context lines, dropped test files, hashes |
| `outcomes.csv` | per task: outcome, reason, apply states, F2P passed/total, P2P failures, timings, cached |
| `summary.md` | counts by reason and the comparison with the reference |
| `<submission>/results.json` | the official `results.json` format (`success_ids`, `failure_ids`, ...) |
| `<submission>/summary.json` | the same summary as data |
| `<submission>/tasks/<id>/` | `patch.original.diff`, `patch.diff`, `pred_apply.txt`, `test_apply.txt`, `report.json.gz`, `status.json.gz`, `log_tail.txt`, `result.json` (and `testlog.out.gz` with `keep_full_log`) |

`<output_dir>/runs.jsonl` gets one line per run, so all runs stay on record.

## Outcome reasons

| Reason | Meaning |
|---|---|
| `resolved` | all FAIL_TO_PASS pass, no PASS_TO_PASS fails |
| `empty_patch` | nothing to evaluate (also when normalization removed everything) |
| `patch_corrupt` | `git apply` could not parse the patch; nothing was applied |
| `patch_rejected_hunks` | some hunks of the patch did not apply |
| `test_patch_rejected_hunks` | some hunks of `test_patch` did not apply |
| `no_tests_ran` | no test result in the log (collection or import error) |
| `f2p_fail` | a FAIL_TO_PASS test failed or did not run |
| `p2p_fail` | only PASS_TO_PASS tests failed |
| `timeout` | the test command ran longer than `timeout_minutes` (pytest prints results only at the end) |
| `error` | Docker or evaluator error (see `result.json`) |

## Cache and interruptions

Finished evaluations are kept in `cache_dir`, keyed by image, `test_patch`, normalized patch, commands and container
limits. A task with the same inputs is not run again, so an interrupted run (Ctrl-C) resumes where it stopped, and
overlapping runs reuse results. Ctrl-C removes the run's containers. Delete the cache folder to force fresh runs.
