# ami_problem_tasks

- Started 2026-12-19T19:46:52Z, finished 2026-12-20T00:10:10Z (UTC)
- Host utsasrg6-PowerEdge-R730xd, 32 CPUs, Docker 27.5.1, git 08e9d4b
- Dataset `/home/rambod/workbench/projects/swe-exp-1/mini-swe-agent-live/dataset/SWE-bench-Live_lite/lite.jsonl`
- Normalization: repair stripped context True, drop test files overlapping
- Workers 8, 4 CPUs and 16g per container, timeout 150 min

## ami-agent

Resolved **52/112**; patches changed by normalization: 92.

| Reason | Tasks |
|---|---|
| resolved | 52 |
| f2p_fail | 40 |
| no_tests_ran | 11 |
| p2p_fail | 7 |
| empty_patch | 1 |
| patch_rejected_hunks | 1 |

Reference `/home/rambod/workbench/projects/swe-exp-1/mini-swe-agent-live/main_experiment/data_preparation/before_evaluation/ami_eval_input/eval/results.json`: 46 of these tasks resolved there.

- Now resolved, not in the reference (17): beancount__beancount-931, conan-io__conan-18037, deepset-ai__haystack-8992, deepset-ai__haystack-8997, kubernetes-client__python-2303, mikedh__trimesh-2363, pallets__flask-5637, projectmesa__mesa-2394, projectmesa__mesa-2418, pvlib__pvlib-python-2249, pvlib__pvlib-python-2400, python-babel__babel-1179, reata__sqllineage-661, reflex-dev__reflex-4510, reflex-dev__reflex-4563, run-llama__llama_deploy-384, theoehrly__fast-f1-699
- Resolved in the reference, not now (11): conan-io__conan-17408, conan-io__conan-17520, conan-io__conan-17917, dynaconf__dynaconf-1249, flexget__flexget-4244, fonttools__fonttools-3682, ipython__ipython-14798, pvlib__pvlib-python-2286, pvlib__pvlib-python-2291, pybamm-team__pybamm-4865, sphinx-doc__sphinx-13127
