# mini-swe-agent_gpt-6.1-sol

mini-SWE-agent (this repository, `minilab` full run `full_run_b0_gpt-6.1-sol`) with model `openai/gpt-6.1-sol` on
SWE-bench-Live **lite**: 300 tasks, one attempt each.

| | |
|---|---|
| Resolved | **123/300 (41.0%)** |
| Failed / empty patch / evaluation stopped (timeout) / not evaluated | 177 / 0 / 0 / 0 |
| Gold patch passes on the evaluation machine | 274/300 (fails 26, timeout 0, not evaluated 0) |
| Resolved among tasks whose gold patch passes | **122/274 (44.5%)** |

- `preds/preds.json`: the patch of every task.
- `trajs/<task>.traj.json`: the full trajectory of every task (every model message, command and output).
- `results/results.json`: evaluation of the patches, in the format of the SWE-bench-Live evaluator's `results.json`
  (`success_ids` = resolved; `error_ids` = evaluation stopped after the time limit).
- The gold patches, evaluated on the same machine in the same run, are in [`../gold_patch`](../gold_patch).
  A task whose gold patch fails there (e.g. tests that need the internet) cannot be resolved there by any agent.

Config files: `swebench.yaml minilab/configs/swelive.yaml minilab/configs/experiments/b0.yaml minilab/configs/models/gpt-6.1-sol.yaml`. Task order: random, seed 42. Created
2026-11-30T20:10:52. Code: commit `48119db6997f`; dataset revision
`babb27e45e072219195db7a744bbf0d3c1a36e56`.
Not exported: the evaluator's raw test logs (`post_patch_log.txt`, up to 59 MB each) and the run's own log files.
