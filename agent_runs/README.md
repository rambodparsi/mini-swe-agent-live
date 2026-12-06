# Agent runs (exported)

Full runs of this repository's agents on SWE-bench-Live, exported in the layout of the leaderboard submissions in
[`patch_diff/mini-swe-agent_vs_leaderboards_preds_and_trajs`](../patch_diff/mini-swe-agent_vs_leaderboards_preds_and_trajs),
so both can be compared with the same tools:

```
<run>/
├── README.md                 model, settings, headline numbers
├── preds/preds.json          the patch of every task
├── trajs/<task>.traj.json    the full trajectory of every task
└── results/results.json      evaluation of the patches (format of the SWE-bench-Live evaluator)

gold_patch/                   the dataset's gold (reference) patches, same layout without trajs/:
├── README.md                 evaluated on the same machine, in the same run, in the same Docker images
├── preds/preds.json
└── results/results.json      a failing gold patch = a task no agent can resolve on that machine
```

## Contents

| Folder | Agent | Source |
|---|---|---|
| `mini-swe-agent_gpt-6.1-sol` | mini-SWE-agent (this repo), plain B0 setup, model `openai/gpt-6.1-sol` | full run on our server |
| `gold_patch` | the dataset's reference patches (no agent, no trajectories) | evaluated in the same full run |
| `ami-agent` | ami-agent v0.7.0, Claude Opus 4.6 | SWE-bench-Live leaderboard submission |
| `tianxicode_deepseek-flash` | TianxiCode, DeepSeek Flash | SWE-bench-Live leaderboard submission |

The two leaderboard submissions are copies of the folders in
[`patch_diff/mini-swe-agent_vs_leaderboards_preds_and_trajs`](../patch_diff/mini-swe-agent_vs_leaderboards_preds_and_trajs)
(source, commit and MIT license there). Their `results/results.json` comes from their own evaluation on their own
machines, not from our server; only our run has a gold-patch check on the same machine.

Export a finished full run:

```bash
python -m minilab.scripts.export_run runs/full_runs/<full run> agent_runs/<name>    # also writes agent_runs/gold_patch
```

Per-task tables against the leaderboard (copy or link the folder next to the submissions, or pass both folders to
`minilab.scripts.leaderboard_tables`). The evaluator's raw test logs are not exported.
