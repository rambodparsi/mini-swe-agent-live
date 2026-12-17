# After evaluation: all three runs evaluated on our server

**Status: waiting for the ami-agent evaluation.** This README will be written once the results are in.

## Planned content

| Folder | Content |
|---|---|
| `gold_patch/` | same as [`../before_evaluation/gold_patch`](../before_evaluation/gold_patch) |
| `mini-swe-agent_gpt-6.1-sol/` | same as [`../before_evaluation/mini-swe-agent_gpt-6.1-sol`](../before_evaluation/mini-swe-agent_gpt-6.1-sol) |
| `ami-agent/` | `preds/preds.json` (unchanged), `results/results.json` from our server, `eval/` (per-task evaluator output), `eval.log` |

Steps after running the command in [`../before_evaluation/README.md`](../before_evaluation/README.md):

1. Copy `gold_patch/` and `mini-swe-agent_gpt-6.1-sol/` from `before_evaluation/`.
2. Create `ami-agent/`: copy `before_evaluation/ami-agent/preds/`, move `ami_eval_input/eval/` and
   `ami_eval_input/eval.log` here, and copy `eval/results.json` to `results/results.json`.
3. Record the SWE-bench-Live evaluator commit, date and number of workers.

This README will then report:

- ami-agent's resolved count on our server (all 300 and the 274 gold-passing tasks), next to the leaderboard result;
- a task-by-task comparison: tasks that flip from resolved to failed and from failed to resolved;
- how the problem tasks came out: the 6 resolved-and-error tasks, falconry__falcon-2419 (empty but resolved),
  hiyouga__llama-factory-7505 (incomplete) and the 15 tasks resolved on the leaderboard although the gold patch fails
  here;
- the caveat that ami-agent's prompt still contained failing-test names and hints.
