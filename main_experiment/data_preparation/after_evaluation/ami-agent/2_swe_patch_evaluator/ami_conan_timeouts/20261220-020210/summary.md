# ami_conan_timeouts

- Started 2026-12-20T02:02:10Z, finished 2026-12-20T07:26:55Z (UTC)
- Host utsasrg6-PowerEdge-R730xd, 32 CPUs, Docker 27.5.1, git 3ec260d
- Dataset `/home/rambod/workbench/projects/swe-exp-1/mini-swe-agent-live/dataset/SWE-bench-Live_lite/lite.jsonl`
- Normalization: repair stripped context True, drop test files overlapping
- Workers 4, 4 CPUs and 16g per container, timeout 300 min

## ami-agent

Resolved **7/8**; patches changed by normalization: 8.

| Reason | Tasks |
|---|---|
| resolved | 7 |
| f2p_fail | 1 |

Reference `/home/rambod/workbench/projects/swe-exp-1/mini-swe-agent-live/main_experiment/data_preparation/before_evaluation/ami_eval_input/eval/results.json`: 3 of these tasks resolved there.

- Now resolved, not in the reference (4): conan-io__conan-17102, conan-io__conan-17123, conan-io__conan-17382, conan-io__conan-17517
- Resolved in the reference, not now (0): none
