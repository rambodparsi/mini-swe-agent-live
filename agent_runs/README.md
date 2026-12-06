# Agent runs on SWE-bench-Live lite

Runs of different agents on the same 300 tasks of SWE-bench-Live **lite** (dataset revision `babb27e`), all in one
layout so they can be compared task by task with the same tools: our mini-SWE-agent full run, the dataset's gold
(reference) patches evaluated on our server, and two leaderboard submissions.

| Folder | What it is | Resolved | Resolved among the 274 tasks whose gold patch passes on our server | Trajectories |
|---|---|---|---|---|
| [`mini-swe-agent_gpt-6.1-sol`](mini-swe-agent_gpt-6.1-sol) | mini-SWE-agent (this repo), plain B0 setup, `openai/gpt-6.1-sol` · our server | **123/300 (41.0%)** | **122/274 (44.5%)** | 300 (`.traj.json`) |
| [`gold_patch`](gold_patch) | the dataset's reference patches, no agent · evaluated in our full run | 274/300 (91.3%) | 274/274 | none |
| [`ami-agent`](ami-agent) | ami-agent v0.7.0, Claude Opus 4.6 · leaderboard submission | 189/300 (63.0%) | 174/274 (63.5%) | 290 (`.json`) |
| [`tianxicode_deepseek-flash`](tianxicode_deepseek-flash) | TianxiCode, DeepSeek Flash · leaderboard submission | 213/300 (71.0%) | 208/274 (75.9%) | 300 (one folder each) |

**Per-task tables:** [`TABLES.md`](TABLES.md): every task, tasks solved by all or none of the agents, mini-SWE-agent
against the other two, and TianxiCode against ami-agent, each with the gold patch.

How to read it:

- **Gold patch:** 26 tasks fail on our server even with the reference fix (e.g. tests that need the internet), so no
  agent can resolve them there. The fair rate for our run is the one among the 274 tasks whose gold patch passes.
- **Leaderboard submissions** were evaluated on their own machines (their `results/results.json`, copied unchanged), not
  on ours. Their second number only restricts their own results to our 274 tasks; it is not a re-evaluation. ami-agent
  resolved 15 and TianxiCode 5 of the 26 tasks whose gold patch fails on our server, which shows that some test
  outcomes depend on the machine.
- The leaderboard folders are copies of [`patch_diff/mini-swe-agent_vs_leaderboards_preds_and_trajs`](../patch_diff/mini-swe-agent_vs_leaderboards_preds_and_trajs)
  (source repository, commit and MIT license there).

Every folder has the same layout (trajectory formats differ by agent):

```
<folder>/
├── README.md                 (our exports) model, settings, headline numbers
├── preds/preds.json          the patch of every task
├── trajs/                    one trajectory per task (missing for gold_patch)
└── results/results.json      evaluation in the format of the SWE-bench-Live evaluator (success_ids = resolved)
```

Export a finished full run:

```bash
python -m minilab.scripts.export_run runs/full_runs/<full run> agent_runs/<name>    # also writes agent_runs/gold_patch
```

Rebuild [`TABLES.md`](TABLES.md) after adding or changing a folder (`--focus` and `--pair` choose the comparisons):

```bash
python -m minilab.scripts.agent_tables agent_runs
```

The evaluator's raw test logs are not exported.
