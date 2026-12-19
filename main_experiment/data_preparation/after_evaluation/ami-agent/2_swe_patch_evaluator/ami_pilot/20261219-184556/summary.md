# ami_pilot

- Started 2026-12-19T18:45:57Z, finished 2026-12-19T19:35:19Z (UTC)
- Host utsasrg6-PowerEdge-R730xd, 32 CPUs, Docker 27.5.1, git ce69862
- Dataset `/home/rambod/workbench/projects/swe-exp-1/mini-swe-agent-live/dataset/SWE-bench-Live_lite/lite.jsonl`
- Normalization: repair stripped context True, drop test files overlapping
- Workers 8, 4 CPUs and 16g per container, timeout 150 min

## ami-agent

Resolved **6/10**; patches changed by normalization: 6.

| Reason | Tasks |
|---|---|
| resolved | 6 |
| f2p_fail | 3 |
| p2p_fail | 1 |

Reference `/home/rambod/workbench/projects/swe-exp-1/mini-swe-agent-live/main_experiment/data_preparation/before_evaluation/ami_eval_input/eval/results.json`: 4 of these tasks resolved there.

- Now resolved, not in the reference (2): projectmesa__mesa-2394, pvlib__pvlib-python-2249
- Resolved in the reference, not now (0): none
