# Agent runs (exported)

Full runs of this repository's agents on SWE-bench-Live, exported in the layout of the leaderboard submissions in
[`patch_diff/mini-swe-agent_vs_leaderboards_preds_and_trajs`](../patch_diff/mini-swe-agent_vs_leaderboards_preds_and_trajs),
so both can be compared with the same tools:

```
<run>/
├── README.md                 model, settings, headline numbers
├── preds/preds.json          the patch of every task
├── trajs/<task>.traj.json    the full trajectory of every task
└── results/
    ├── results.json          evaluation of the patches (format of the SWE-bench-Live evaluator)
    └── gold_results.json     evaluation of the dataset's gold patches on the same machine
```

Export a finished full run:

```bash
python -m minilab.scripts.export_run runs/full_runs/<full run> agent_runs/<name>
```

Per-task tables against the leaderboard (copy or link the folder next to the submissions, or pass both folders to
`minilab.scripts.leaderboard_tables`). The evaluator's raw test logs are not exported.
