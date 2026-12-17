# gold_patch

The dataset's gold (reference) patches for SWE-bench-Live **lite**, evaluated on the machine and in
the run that produced [`../mini-swe-agent_gpt-6.1-sol`](../mini-swe-agent_gpt-6.1-sol) (full run `full_run_b0_gpt-6.1-sol`), right after each agent patch
and in the same Docker image. There are no trajectories: a gold patch is not made by an agent.

| | |
|---|---|
| Gold patch passes | **274/300** |
| Fails / evaluation stopped (timeout) / not evaluated | 26 / 0 / 0 |

A failing gold patch means the task's tests do not pass on this machine even with the reference fix (e.g. tests that
need the internet), so no agent can resolve that task here. `results/results.json` uses the format of the
SWE-bench-Live evaluator. Dataset revision `babb27e45e072219195db7a744bbf0d3c1a36e56`.
