# mini-swe-agent_gpt-6.1-sol vs other agents, per task

3 agents and the gold patch on the 300 tasks of SWE-bench-Live lite, from each folder's `results/results.json` (see [`README.md`](README.md) for where each run comes from and where it was evaluated). Rebuild with `python -m minilab.scripts.agent_tables agent_runs`.

## Summary

| agent | resolved | resolved among the tasks whose gold patch passes here |
|---|---|---|
| mini-swe-agent_gpt-6.1-sol | **123/300** | 122/274 |
| tianxicode_deepseek-flash | **213/300** | 208/274 |
| ami-agent | **189/300** | 174/274 |
| gold_patch (reference, not an agent) | **274/300** | – |

- Tasks by number of agents that solved them: 3 of 3: 80, 2 of 3: 91, 1 of 3: 103, 0 of 3: 26.
- Gold patch passes on our server for 274 tasks; for the other 26, even the reference fix fails there, so no agent can resolve them there. Leaderboard agents were evaluated on their own machines.
- Legend: ✅ resolved · ❌ failed (the patch did not pass the tests) · ⬜ empty patch · ⚠️ evaluation error · … not evaluated. In the `gold` column ✅ = the reference patch passes on our server.

## Contents

- [1. Every task](#1-every-task): each agent's outcome, how many agents solved it, and the gold patch
- [2. Resolved by all agents (80 tasks)](#2-resolved-by-all-agents-80-tasks): tasks every agent solved
- [3. Resolved by none of the agents (26 tasks)](#3-resolved-by-none-of-the-agents-26-tasks): tasks no agent solved; gold shows which can be solved here
- [4. mini-swe-agent_gpt-6.1-sol vs the other agents](#4-mini-swe-agent_gpt-61-sol-vs-the-other-agents): tasks all other agents solved but mini-swe-agent_gpt-6.1-sol did not, and the reverse
  - [4a. Resolved by tianxicode_deepseek-flash and ami-agent, not by mini-swe-agent_gpt-6.1-sol (53 tasks)](#4a-resolved-by-tianxicode_deepseek-flash-and-ami-agent-not-by-mini-swe-agent_gpt-61-sol-53-tasks): mini-swe-agent_gpt-6.1-sol ❌, all others ✅
  - [4b. Resolved by mini-swe-agent_gpt-6.1-sol, by none of the others (5 tasks)](#4b-resolved-by-mini-swe-agent_gpt-61-sol-by-none-of-the-others-5-tasks): only mini-swe-agent_gpt-6.1-sol ✅
- [5. tianxicode_deepseek-flash vs ami-agent](#5-tianxicode_deepseek-flash-vs-ami-agent): tasks one of the two solved and the other did not, with the other columns for reference
  - [5a. Resolved by tianxicode_deepseek-flash, not by ami-agent (80 tasks)](#5a-resolved-by-tianxicode_deepseek-flash-not-by-ami-agent-80-tasks): tianxicode_deepseek-flash ✅, ami-agent not
  - [5b. Resolved by ami-agent, not by tianxicode_deepseek-flash (56 tasks)](#5b-resolved-by-ami-agent-not-by-tianxicode_deepseek-flash-56-tasks): ami-agent ✅, tianxicode_deepseek-flash not

## 1. Every task

`solved by` counts agents only (0–3); `gold` is the reference patch on our server.

| instance_id | mini-swe-agent_gpt-6.1-sol | tianxicode_deepseek-flash | ami-agent | solved by | gold |
|---|---|---|---|---|---|
| **resolved** | **123/300** | **213/300** | **189/300** |  | **274/300** |
| aiogram__aiogram-1594 | ❌ | ✅ | ❌ | 1 | ✅ |
| amoffat__sh-744 | ✅ | ✅ | ✅ | 3 | ✅ |
| arviz-devs__arviz-2413 | ❌ | ✅ | ❌ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3749 | ❌ | ✅ | ❌ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3764 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3767 | ✅ | ❌ | ✅ | 2 | ✅ |
| aws-cloudformation__cfn-lint-3768 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3770 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3779 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3789 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3798 | ❌ | ❌ | ❌ | 0 | ✅ |
| aws-cloudformation__cfn-lint-3805 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3817 | ✅ | ❌ | ✅ | 2 | ✅ |
| aws-cloudformation__cfn-lint-3821 | ✅ | ❌ | ✅ | 2 | ✅ |
| aws-cloudformation__cfn-lint-3854 | ✅ | ❌ | ✅ | 2 | ✅ |
| aws-cloudformation__cfn-lint-3855 | ✅ | ❌ | ❌ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3856 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3862 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3866 | ❌ | ❌ | ❌ | 0 | ✅ |
| aws-cloudformation__cfn-lint-3875 | ✅ | ❌ | ✅ | 2 | ✅ |
| aws-cloudformation__cfn-lint-3890 | ✅ | ❌ | ✅ | 2 | ✅ |
| aws-cloudformation__cfn-lint-3947 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-3982 | ✅ | ❌ | ✅ | 2 | ✅ |
| aws-cloudformation__cfn-lint-4002 | ✅ | ❌ | ✅ | 2 | ✅ |
| aws-cloudformation__cfn-lint-4009 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-4016 | ❌ | ❌ | ✅ | 1 | ✅ |
| aws-cloudformation__cfn-lint-4023 | ✅ | ❌ | ✅ | 2 | ✅ |
| aws-cloudformation__cfn-lint-4032 | ✅ | ❌ | ✅ | 2 | ✅ |
| aws-cloudformation__cfn-lint-4051 | ❌ | ❌ | ✅ | 1 | ✅ |
| beancount__beancount-931 | ✅ | ✅ | ✅ | 3 | ✅ |
| beetbox__beets-5457 | ❌ | ✅ | ✅ | 2 | ✅ |
| beetbox__beets-5495 | ✅ | ✅ | ✅ | 3 | ✅ |
| beetbox__beets-5682 | ❌ | ✅ | ❌ | 1 | ✅ |
| beeware__briefcase-2075 | ✅ | ✅ | ✅ | 3 | ✅ |
| beeware__briefcase-2085 | ✅ | ✅ | ✅ | 3 | ✅ |
| beeware__briefcase-2088 | ✅ | ❌ | ✅ | 2 | ✅ |
| beeware__briefcase-2214 | ❌ | ❌ | ✅ | 1 | ✅ |
| bridgecrewio__checkov-6893 | ❌ | ❌ | ✅ | 1 | ❌ |
| bridgecrewio__checkov-6895 | ✅ | ❌ | ❌ | 1 | ✅ |
| bridgecrewio__checkov-7002 | ✅ | ❌ | ✅ | 2 | ✅ |
| conan-io__conan-17092 | ❌ | ✅ | ❌ | 1 | ✅ |
| conan-io__conan-17102 | ❌ | ✅ | ✅ | 2 | ✅ |
| conan-io__conan-17117 | ❌ | ✅ | ✅ | 2 | ✅ |
| conan-io__conan-17123 | ❌ | ✅ | ✅ | 2 | ✅ |
| conan-io__conan-17129 | ❌ | ✅ | ✅ | 2 | ✅ |
| conan-io__conan-17132 | ❌ | ✅ | ❌ | 1 | ✅ |
| conan-io__conan-17183 | ✅ | ✅ | ✅ | 3 | ✅ |
| conan-io__conan-17266 | ❌ | ✅ | ✅ | 2 | ❌ |
| conan-io__conan-17292 | ✅ | ✅ | ✅ | 3 | ✅ |
| conan-io__conan-17300 | ✅ | ✅ | ✅ | 3 | ✅ |
| conan-io__conan-17301 | ✅ | ✅ | ✅ | 3 | ✅ |
| conan-io__conan-17302 | ❌ | ✅ | ✅ | 2 | ✅ |
| conan-io__conan-17326 | ✅ | ✅ | ✅ | 3 | ✅ |
| conan-io__conan-17366 | ❌ | ✅ | ❌ | 1 | ✅ |
| conan-io__conan-17382 | ❌ | ✅ | ✅ | 2 | ✅ |
| conan-io__conan-17408 | ✅ | ✅ | ✅ | 3 | ✅ |
| conan-io__conan-17514 | ❌ | ✅ | ❌ | 1 | ✅ |
| conan-io__conan-17517 | ❌ | ✅ | ✅ | 2 | ✅ |
| conan-io__conan-17520 | ❌ | ✅ | ✅ | 2 | ✅ |
| conan-io__conan-17532 | ✅ | ✅ | ✅ | 3 | ✅ |
| conan-io__conan-17538 | ❌ | ❌ | ⬜ | 0 | ✅ |
| conan-io__conan-17708 | ❌ | ✅ | ❌ | 1 | ✅ |
| conan-io__conan-17725 | ❌ | ✅ | ❌ | 1 | ✅ |
| conan-io__conan-17781 | ❌ | ✅ | ❌ | 1 | ✅ |
| conan-io__conan-17819 | ❌ | ✅ | ❌ | 1 | ✅ |
| conan-io__conan-17917 | ❌ | ✅ | ✅ | 2 | ✅ |
| conan-io__conan-17923 | ✅ | ✅ | ✅ | 3 | ✅ |
| conan-io__conan-17967 | ✅ | ✅ | ⬜ | 2 | ✅ |
| conan-io__conan-18028 | ❌ | ✅ | ✅ | 2 | ✅ |
| conan-io__conan-18037 | ❌ | ✅ | ✅ | 2 | ✅ |
| cyclotruc__gitingest-115 | ❌ | ✅ | ✅ | 2 | ✅ |
| cyclotruc__gitingest-134 | ❌ | ❌ | ❌ | 0 | ❌ |
| cyclotruc__gitingest-94 | ✅ | ✅ | ✅ | 3 | ✅ |
| deepset-ai__haystack-8489 | ✅ | ✅ | ❌ | 2 | ✅ |
| deepset-ai__haystack-8525 | ❌ | ✅ | ❌ | 1 | ✅ |
| deepset-ai__haystack-8609 | ✅ | ✅ | ✅ | 3 | ✅ |
| deepset-ai__haystack-8619 | ✅ | ✅ | ❌ | 2 | ✅ |
| deepset-ai__haystack-8725 | ✅ | ✅ | ✅ | 3 | ✅ |
| deepset-ai__haystack-8799 | ❌ | ✅ | ✅ | 2 | ✅ |
| deepset-ai__haystack-8879 | ❌ | ✅ | ❌ | 1 | ✅ |
| deepset-ai__haystack-8940 | ❌ | ✅ | ✅ | 2 | ✅ |
| deepset-ai__haystack-8969 | ✅ | ✅ | ✅ | 3 | ✅ |
| deepset-ai__haystack-8973 | ✅ | ✅ | ✅ | 3 | ✅ |
| deepset-ai__haystack-8981 | ❌ | ✅ | ❌ | 1 | ✅ |
| deepset-ai__haystack-8992 | ❌ | ✅ | ✅ | 2 | ✅ |
| deepset-ai__haystack-8993 | ❌ | ✅ | ❌ | 1 | ✅ |
| deepset-ai__haystack-8997 | ✅ | ✅ | ✅ | 3 | ✅ |
| deepset-ai__haystack-9027 | ❌ | ✅ | ❌ | 1 | ✅ |
| deepset-ai__haystack-9066 | ❌ | ✅ | ✅ | 2 | ✅ |
| delgan__loguru-1297 | ❌ | ✅ | ✅ | 2 | ✅ |
| delgan__loguru-1306 | ❌ | ✅ | ✅ | 2 | ✅ |
| dynaconf__dynaconf-1225 | ❌ | ✅ | ✅ | 2 | ✅ |
| dynaconf__dynaconf-1238 | ❌ | ✅ | ❌ | 1 | ✅ |
| dynaconf__dynaconf-1241 | ✅ | ✅ | ✅ | 3 | ✅ |
| dynaconf__dynaconf-1249 | ❌ | ✅ | ✅ | 2 | ✅ |
| encode__starlette-2812 | ✅ | ✅ | ❌ | 2 | ✅ |
| facebookresearch__hydra-3005 | ❌ | ✅ | ❌ | 1 | ✅ |
| falconry__falcon-2366 | ✅ | ✅ | ❌ | 2 | ✅ |
| falconry__falcon-2419 | ❌ | ❌ | ✅ | 1 | ✅ |
| feast-dev__feast-5036 | ✅ | ✅ | ✅ | 3 | ✅ |
| flexget__flexget-4244 | ❌ | ✅ | ✅ | 2 | ✅ |
| flexget__flexget-4306 | ✅ | ✅ | ✅ | 3 | ✅ |
| fonttools__fonttools-3682 | ❌ | ✅ | ✅ | 2 | ✅ |
| fonttools__fonttools-3726 | ❌ | ❌ | ✅ | 1 | ✅ |
| geopandas__geopandas-3471 | ❌ | ❌ | ✅ | 1 | ❌ |
| hiyouga__llama-factory-7505 | ✅ | ❌ | ⬜ | 1 | ✅ |
| huggingface__smolagents-285 | ❌ | ❌ | ✅ | 1 | ❌ |
| huggingface__smolagents-405 | ❌ | ❌ | ✅ | 1 | ❌ |
| huggingface__smolagents-731 | ❌ | ❌ | ❌ | 0 | ❌ |
| huggingface__smolagents-843 | ❌ | ❌ | ✅ | 1 | ❌ |
| icloud-photos-downloader__icloud_photos_downloader-1060 | ✅ | ✅ | ✅ | 3 | ✅ |
| instructlab__instructlab-2526 | ✅ | ❌ | ✅ | 2 | ✅ |
| instructlab__instructlab-2540 | ❌ | ❌ | ✅ | 1 | ✅ |
| instructlab__instructlab-2548 | ❌ | ✅ | ✅ | 2 | ✅ |
| instructlab__instructlab-2572 | ❌ | ❌ | ❌ | 0 | ✅ |
| instructlab__instructlab-2585 | ❌ | ✅ | ❌ | 1 | ✅ |
| instructlab__instructlab-2592 | ❌ | ❌ | ❌ | 0 | ✅ |
| instructlab__instructlab-2825 | ❌ | ❌ | ❌ | 0 | ✅ |
| instructlab__instructlab-2886 | ❌ | ✅ | ❌ | 1 | ✅ |
| instructlab__instructlab-2927 | ❌ | ✅ | ❌ | 1 | ✅ |
| instructlab__instructlab-3060 | ✅ | ❌ | ✅ | 2 | ✅ |
| instructlab__instructlab-3118 | ✅ | ❌ | ✅ | 2 | ✅ |
| ipython__ipython-14695 | ✅ | ✅ | ✅ | 3 | ✅ |
| ipython__ipython-14798 | ❌ | ✅ | ✅ | 2 | ✅ |
| ipython__ipython-14822 | ✅ | ✅ | ✅ | 3 | ✅ |
| ipython__ipython-14838 | ❌ | ✅ | ✅ | 2 | ✅ |
| iterative__dvc-10711 | ✅ | ✅ | ✅ | 3 | ✅ |
| jazzband__tablib-613 | ✅ | ✅ | ❌ | 2 | ✅ |
| joke2k__faker-2142 | ❌ | ❌ | ❌ | 0 | ✅ |
| joke2k__faker-2155 | ✅ | ✅ | ✅ | 3 | ✅ |
| joke2k__faker-2162 | ❌ | ❌ | ✅ | 1 | ✅ |
| joke2k__faker-2173 | ✅ | ✅ | ✅ | 3 | ✅ |
| joke2k__faker-2190 | ✅ | ✅ | ✅ | 3 | ✅ |
| jupyterlab__jupyter-ai-1022 | ❌ | ✅ | ❌ | 1 | ✅ |
| jupyterlab__jupyter-ai-1125 | ❌ | ✅ | ⚠️ | 1 | ✅ |
| jupyterlab__jupyter-ai-1294 | ❌ | ✅ | ✅ | 2 | ✅ |
| kedro-org__kedro-4387 | ❌ | ❌ | ✅ | 1 | ✅ |
| kedro-org__kedro-4406 | ❌ | ❌ | ✅ | 1 | ❌ |
| kedro-org__kedro-4408 | ❌ | ❌ | ✅ | 1 | ❌ |
| kedro-org__kedro-4427 | ❌ | ❌ | ✅ | 1 | ❌ |
| kedro-org__kedro-4580 | ❌ | ❌ | ❌ | 0 | ✅ |
| keras-team__keras-20389 | ✅ | ✅ | ✅ | 3 | ✅ |
| keras-team__keras-20396 | ❌ | ✅ | ❌ | 1 | ✅ |
| keras-team__keras-20443 | ✅ | ✅ | ✅ | 3 | ✅ |
| keras-team__keras-20534 | ❌ | ✅ | ❌ | 1 | ✅ |
| keras-team__keras-20609 | ✅ | ✅ | ✅ | 3 | ✅ |
| keras-team__keras-20880 | ✅ | ✅ | ❌ | 2 | ✅ |
| keras-team__keras-21072 | ❌ | ✅ | ✅ | 2 | ✅ |
| koxudaxi__datamodel-code-generator-2259 | ❌ | ✅ | ✅ | 2 | ✅ |
| koxudaxi__datamodel-code-generator-2327 | ❌ | ✅ | ✅ | 2 | ✅ |
| koxudaxi__datamodel-code-generator-2349 | ✅ | ✅ | ✅ | 3 | ✅ |
| kozea__weasyprint-2300 | ✅ | ✅ | ✅ | 3 | ✅ |
| kozea__weasyprint-2303 | ✅ | ✅ | ✅ | 3 | ✅ |
| kozea__weasyprint-2387 | ❌ | ✅ | ❌ | 1 | ✅ |
| kozea__weasyprint-2398 | ❌ | ✅ | ✅ | 2 | ✅ |
| kozea__weasyprint-2405 | ✅ | ✅ | ✅ | 3 | ✅ |
| kubernetes-client__python-2303 | ✅ | ❌ | ❌ | 1 | ✅ |
| matplotlib__matplotlib-28933 | ❌ | ✅ | ❌ | 1 | ✅ |
| matplotlib__matplotlib-29007 | ❌ | ✅ | ❌ | 1 | ✅ |
| matplotlib__matplotlib-29249 | ✅ | ✅ | ✅ | 3 | ✅ |
| matplotlib__matplotlib-29258 | ✅ | ✅ | ✅ | 3 | ✅ |
| matplotlib__matplotlib-29285 | ✅ | ✅ | ✅ | 3 | ✅ |
| matplotlib__matplotlib-29388 | ✅ | ✅ | ✅ | 3 | ✅ |
| matplotlib__matplotlib-29431 | ❌ | ✅ | ❌ | 1 | ✅ |
| matplotlib__matplotlib-29486 | ✅ | ✅ | ❌ | 2 | ✅ |
| matplotlib__matplotlib-29537 | ✅ | ✅ | ✅ | 3 | ✅ |
| matplotlib__matplotlib-29689 | ❌ | ✅ | ❌ | 1 | ✅ |
| matplotlib__matplotlib-29721 | ✅ | ✅ | ✅ | 3 | ✅ |
| matplotlib__matplotlib-29781 | ❌ | ❌ | ❌ | 0 | ✅ |
| mikedh__trimesh-2354 | ❌ | ❌ | ✅ | 1 | ✅ |
| mikedh__trimesh-2363 | ✅ | ✅ | ✅ | 3 | ✅ |
| modelcontextprotocol__python-sdk-167 | ❌ | ✅ | ✅ | 2 | ✅ |
| modelcontextprotocol__python-sdk-222 | ❌ | ✅ | ❌ | 1 | ✅ |
| pallets__flask-5626 | ✅ | ✅ | ✅ | 3 | ✅ |
| pallets__flask-5637 | ✅ | ✅ | ✅ | 3 | ✅ |
| patroni__patroni-3198 | ❌ | ✅ | ✅ | 2 | ✅ |
| pdm-project__pdm-3237 | ❌ | ✅ | ❌ | 1 | ✅ |
| pdm-project__pdm-3250 | ❌ | ✅ | ❌ | 1 | ✅ |
| pdm-project__pdm-3255 | ✅ | ✅ | ✅ | 3 | ✅ |
| pdm-project__pdm-3314 | ❌ | ✅ | ❌ | 1 | ✅ |
| pdm-project__pdm-3374 | ❌ | ✅ | ❌ | 1 | ✅ |
| pdm-project__pdm-3419 | ❌ | ✅ | ⬜ | 1 | ✅ |
| pdm-project__pdm-3420 | ✅ | ✅ | ✅ | 3 | ✅ |
| privacyidea__privacyidea-4206 | ❌ | ❌ | ❌ | 0 | ❌ |
| privacyidea__privacyidea-4223 | ❌ | ❌ | ❌ | 0 | ❌ |
| privacyidea__privacyidea-4226 | ❌ | ❌ | ✅ | 1 | ❌ |
| privacyidea__privacyidea-4233 | ✅ | ❌ | ❌ | 1 | ✅ |
| privacyidea__privacyidea-4251 | ❌ | ❌ | ❌ | 0 | ✅ |
| projectmesa__mesa-2394 | ✅ | ✅ | ✅ | 3 | ✅ |
| projectmesa__mesa-2418 | ❌ | ✅ | ✅ | 2 | ✅ |
| projectmesa__mesa-2523 | ✅ | ✅ | ❌ | 2 | ✅ |
| projectmesa__mesa-2605 | ❌ | ✅ | ✅ | 2 | ✅ |
| projectmesa__mesa-2632 | ✅ | ✅ | ✅ | 3 | ✅ |
| pvlib__pvlib-python-2249 | ✅ | ✅ | ✅ | 3 | ✅ |
| pvlib__pvlib-python-2286 | ✅ | ✅ | ✅ | 3 | ✅ |
| pvlib__pvlib-python-2291 | ❌ | ✅ | ✅ | 2 | ✅ |
| pvlib__pvlib-python-2292 | ✅ | ✅ | ❌ | 2 | ✅ |
| pvlib__pvlib-python-2341 | ✅ | ✅ | ✅ | 3 | ✅ |
| pvlib__pvlib-python-2393 | ✅ | ✅ | ✅ | 3 | ✅ |
| pvlib__pvlib-python-2400 | ✅ | ✅ | ✅ | 3 | ✅ |
| pybamm-team__pybamm-4644 | ✅ | ✅ | ✅ | 3 | ✅ |
| pybamm-team__pybamm-4816 | ✅ | ❌ | ✅ | 2 | ✅ |
| pybamm-team__pybamm-4865 | ✅ | ✅ | ✅ | 3 | ✅ |
| pydata__xarray-10076 | ✅ | ✅ | ⬜ | 2 | ❌ |
| pydata__xarray-9586 | ❌ | ✅ | ✅ | 2 | ✅ |
| pydata__xarray-9636 | ❌ | ❌ | ❌ | 0 | ✅ |
| pydata__xarray-9760 | ❌ | ✅ | ❌ | 1 | ✅ |
| pydata__xarray-9765 | ❌ | ✅ | ❌ | 1 | ❌ |
| pydata__xarray-9971 | ❌ | ❌ | ⬜ | 0 | ❌ |
| pydata__xarray-9974 | ✅ | ✅ | ✅ | 3 | ✅ |
| pylint-dev__pylint-10044 | ❌ | ✅ | ✅ | 2 | ✅ |
| pylint-dev__pylint-10062 | ❌ | ✅ | ✅ | 2 | ✅ |
| pylint-dev__pylint-10089 | ✅ | ✅ | ✅ | 3 | ✅ |
| pylint-dev__pylint-10097 | ❌ | ✅ | ❌ | 1 | ✅ |
| pylint-dev__pylint-10240 | ✅ | ✅ | ❌ | 2 | ✅ |
| pypa__twine-1225 | ✅ | ✅ | ✅ | 3 | ✅ |
| pypsa__pypsa-1091 | ❌ | ❌ | ✅ | 1 | ❌ |
| pypsa__pypsa-1112 | ❌ | ❌ | ✅ | 1 | ❌ |
| pypsa__pypsa-1172 | ✅ | ❌ | ✅ | 2 | ✅ |
| pypsa__pypsa-1195 | ❌ | ❌ | ❌ | 0 | ❌ |
| python-babel__babel-1141 | ✅ | ✅ | ✅ | 3 | ✅ |
| python-babel__babel-1163 | ✅ | ✅ | ✅ | 3 | ✅ |
| python-babel__babel-1164 | ❌ | ✅ | ❌ | 1 | ✅ |
| python-babel__babel-1179 | ❌ | ✅ | ✅ | 2 | ✅ |
| python-babel__babel-1194 | ✅ | ✅ | ✅ | 3 | ✅ |
| python-control__python-control-1064 | ❌ | ✅ | ❌ | 1 | ✅ |
| python-control__python-control-1111 | ✅ | ✅ | ✅ | 3 | ✅ |
| python-control__python-control-1142 | ❌ | ✅ | ❌ | 1 | ✅ |
| python-telegram-bot__python-telegram-bot-4617 | ❌ | ❌ | ❌ | 0 | ❌ |
| python-telegram-bot__python-telegram-bot-4626 | ❌ | ❌ | ✅ | 1 | ❌ |
| python-telegram-bot__python-telegram-bot-4673 | ❌ | ❌ | ❌ | 0 | ❌ |
| pytorch__torchtune-1806 | ✅ | ✅ | ✅ | 3 | ✅ |
| pytorch__torchtune-2066 | ❌ | ✅ | ❌ | 1 | ✅ |
| pytorch__torchtune-2139 | ❌ | ✅ | ❌ | 1 | ✅ |
| qtile__qtile-5154 | ✅ | ✅ | ❌ | 2 | ✅ |
| reata__sqllineage-661 | ❌ | ✅ | ✅ | 2 | ✅ |
| reata__sqllineage-694 | ❌ | ✅ | ✅ | 2 | ✅ |
| reflex-dev__reflex-4087 | ✅ | ✅ | ✅ | 3 | ✅ |
| reflex-dev__reflex-4129 | ❌ | ✅ | ❌ | 1 | ✅ |
| reflex-dev__reflex-4266 | ❌ | ✅ | ✅ | 2 | ✅ |
| reflex-dev__reflex-4347 | ❌ | ✅ | ❌ | 1 | ✅ |
| reflex-dev__reflex-4371 | ✅ | ✅ | ⚠️ | 2 | ✅ |
| reflex-dev__reflex-4427 | ❌ | ✅ | ❌ | 1 | ✅ |
| reflex-dev__reflex-4510 | ✅ | ✅ | ✅ | 3 | ✅ |
| reflex-dev__reflex-4563 | ❌ | ✅ | ✅ | 2 | ✅ |
| reflex-dev__reflex-4711 | ❌ | ❌ | ❌ | 0 | ✅ |
| reflex-dev__reflex-4717 | ❌ | ✅ | ❌ | 1 | ✅ |
| reflex-dev__reflex-4720 | ❌ | ❌ | ❌ | 0 | ✅ |
| reflex-dev__reflex-5039 | ❌ | ✅ | ⚠️ | 1 | ✅ |
| run-llama__llama_deploy-330 | ❌ | ✅ | ✅ | 2 | ❌ |
| run-llama__llama_deploy-356 | ❌ | ✅ | ✅ | 2 | ❌ |
| run-llama__llama_deploy-372 | ❌ | ✅ | ⬜ | 1 | ✅ |
| run-llama__llama_deploy-384 | ✅ | ✅ | ✅ | 3 | ✅ |
| run-llama__llama_deploy-397 | ✅ | ✅ | ❌ | 2 | ✅ |
| run-llama__llama_deploy-399 | ❌ | ✅ | ❌ | 1 | ✅ |
| run-llama__llama_deploy-438 | ❌ | ✅ | ❌ | 1 | ✅ |
| run-llama__llama_deploy-458 | ❌ | ❌ | ⬜ | 0 | ✅ |
| scrapy-plugins__scrapy-splash-324 | ✅ | ✅ | ❌ | 2 | ✅ |
| shapely__shapely-2224 | ❌ | ✅ | ✅ | 2 | ✅ |
| shapely__shapely-2226 | ✅ | ✅ | ✅ | 3 | ✅ |
| shapely__shapely-2255 | ✅ | ✅ | ⬜ | 2 | ✅ |
| sissbruecker__linkding-971 | ❌ | ✅ | ❌ | 1 | ✅ |
| sissbruecker__linkding-984 | ✅ | ✅ | ❌ | 2 | ✅ |
| sissbruecker__linkding-989 | ✅ | ✅ | ✅ | 3 | ✅ |
| sissbruecker__linkding-995 | ✅ | ❌ | ✅ | 2 | ✅ |
| sissbruecker__linkding-999 | ❌ | ✅ | ❌ | 1 | ✅ |
| sphinx-doc__sphinx-12975 | ❌ | ✅ | ❌ | 1 | ✅ |
| sphinx-doc__sphinx-13127 | ❌ | ✅ | ✅ | 2 | ✅ |
| sphinx-doc__sphinx-13200 | ❌ | ✅ | ❌ | 1 | ✅ |
| sphinx-doc__sphinx-13253 | ❌ | ✅ | ✅ | 2 | ✅ |
| sphinx-doc__sphinx-13261 | ✅ | ✅ | ❌ | 2 | ✅ |
| sphinx-doc__sphinx-13318 | ❌ | ✅ | ❌ | 1 | ✅ |
| stanford-crfm__helm-3467 | ❌ | ❌ | ❌ | 0 | ✅ |
| stanfordnlp__dspy-1609 | ❌ | ❌ | ✅ | 1 | ✅ |
| stanfordnlp__dspy-1651 | ✅ | ✅ | ✅ | 3 | ✅ |
| stanfordnlp__dspy-1741 | ❌ | ❌ | ✅ | 1 | ✅ |
| stanfordnlp__dspy-1801 | ❌ | ✅ | ❌ | 1 | ✅ |
| streamlink__streamlink-6242 | ✅ | ✅ | ✅ | 3 | ✅ |
| streamlink__streamlink-6328 | ❌ | ❌ | ✅ | 1 | ✅ |
| streamlink__streamlink-6338 | ❌ | ✅ | ❌ | 1 | ✅ |
| streamlink__streamlink-6361 | ✅ | ✅ | ✅ | 3 | ✅ |
| streamlink__streamlink-6381 | ❌ | ✅ | ✅ | 2 | ✅ |
| streamlink__streamlink-6389 | ✅ | ✅ | ✅ | 3 | ✅ |
| streamlink__streamlink-6439 | ✅ | ✅ | ✅ | 3 | ✅ |
| sympy__sympy-27462 | ✅ | ✅ | ✅ | 3 | ✅ |
| theoehrly__fast-f1-699 | ✅ | ❌ | ✅ | 2 | ✅ |
| tox-dev__tox-3388 | ❌ | ❌ | ❌ | 0 | ✅ |
| tox-dev__tox-3409 | ❌ | ❌ | ✅ | 1 | ✅ |
| urllib3__urllib3-3527 | ❌ | ❌ | ❌ | 0 | ❌ |
| wemake-services__wemake-python-styleguide-3114 | ❌ | ❌ | ✅ | 1 | ✅ |
| wemake-services__wemake-python-styleguide-3117 | ✅ | ✅ | ✅ | 3 | ✅ |
| wemake-services__wemake-python-styleguide-3128 | ❌ | ❌ | ❌ | 0 | ✅ |
| wemake-services__wemake-python-styleguide-3129 | ✅ | ✅ | ✅ | 3 | ✅ |
| wemake-services__wemake-python-styleguide-3195 | ❌ | ❌ | ✅ | 1 | ✅ |
| wireservice__csvkit-1274 | ✅ | ✅ | ✅ | 3 | ✅ |
| wireservice__csvkit-1281 | ❌ | ✅ | ✅ | 2 | ✅ |
| yt-dlp__yt-dlp-11425 | ✅ | ✅ | ✅ | 3 | ✅ |
| yt-dlp__yt-dlp-11880 | ✅ | ✅ | ✅ | 3 | ✅ |
| yt-dlp__yt-dlp-12684 | ❌ | ✅ | ❌ | 1 | ✅ |
| yt-dlp__yt-dlp-12714 | ❌ | ✅ | ✅ | 2 | ✅ |

## 2. Resolved by all agents (80 tasks)

80 tasks; the gold patch passes for 80 of them.

| # | instance_id | mini-swe-agent_gpt-6.1-sol | tianxicode_deepseek-flash | ami-agent | solved by | gold |
|---|---|---|---|---|---|---|
| 1 | amoffat__sh-744 | ✅ | ✅ | ✅ | 3 | ✅ |
| 2 | beancount__beancount-931 | ✅ | ✅ | ✅ | 3 | ✅ |
| 3 | beetbox__beets-5495 | ✅ | ✅ | ✅ | 3 | ✅ |
| 4 | beeware__briefcase-2075 | ✅ | ✅ | ✅ | 3 | ✅ |
| 5 | beeware__briefcase-2085 | ✅ | ✅ | ✅ | 3 | ✅ |
| 6 | conan-io__conan-17183 | ✅ | ✅ | ✅ | 3 | ✅ |
| 7 | conan-io__conan-17292 | ✅ | ✅ | ✅ | 3 | ✅ |
| 8 | conan-io__conan-17300 | ✅ | ✅ | ✅ | 3 | ✅ |
| 9 | conan-io__conan-17301 | ✅ | ✅ | ✅ | 3 | ✅ |
| 10 | conan-io__conan-17326 | ✅ | ✅ | ✅ | 3 | ✅ |
| 11 | conan-io__conan-17408 | ✅ | ✅ | ✅ | 3 | ✅ |
| 12 | conan-io__conan-17532 | ✅ | ✅ | ✅ | 3 | ✅ |
| 13 | conan-io__conan-17923 | ✅ | ✅ | ✅ | 3 | ✅ |
| 14 | cyclotruc__gitingest-94 | ✅ | ✅ | ✅ | 3 | ✅ |
| 15 | deepset-ai__haystack-8609 | ✅ | ✅ | ✅ | 3 | ✅ |
| 16 | deepset-ai__haystack-8725 | ✅ | ✅ | ✅ | 3 | ✅ |
| 17 | deepset-ai__haystack-8969 | ✅ | ✅ | ✅ | 3 | ✅ |
| 18 | deepset-ai__haystack-8973 | ✅ | ✅ | ✅ | 3 | ✅ |
| 19 | deepset-ai__haystack-8997 | ✅ | ✅ | ✅ | 3 | ✅ |
| 20 | dynaconf__dynaconf-1241 | ✅ | ✅ | ✅ | 3 | ✅ |
| 21 | feast-dev__feast-5036 | ✅ | ✅ | ✅ | 3 | ✅ |
| 22 | flexget__flexget-4306 | ✅ | ✅ | ✅ | 3 | ✅ |
| 23 | icloud-photos-downloader__icloud_photos_downloader-1060 | ✅ | ✅ | ✅ | 3 | ✅ |
| 24 | ipython__ipython-14695 | ✅ | ✅ | ✅ | 3 | ✅ |
| 25 | ipython__ipython-14822 | ✅ | ✅ | ✅ | 3 | ✅ |
| 26 | iterative__dvc-10711 | ✅ | ✅ | ✅ | 3 | ✅ |
| 27 | joke2k__faker-2155 | ✅ | ✅ | ✅ | 3 | ✅ |
| 28 | joke2k__faker-2173 | ✅ | ✅ | ✅ | 3 | ✅ |
| 29 | joke2k__faker-2190 | ✅ | ✅ | ✅ | 3 | ✅ |
| 30 | keras-team__keras-20389 | ✅ | ✅ | ✅ | 3 | ✅ |
| 31 | keras-team__keras-20443 | ✅ | ✅ | ✅ | 3 | ✅ |
| 32 | keras-team__keras-20609 | ✅ | ✅ | ✅ | 3 | ✅ |
| 33 | koxudaxi__datamodel-code-generator-2349 | ✅ | ✅ | ✅ | 3 | ✅ |
| 34 | kozea__weasyprint-2300 | ✅ | ✅ | ✅ | 3 | ✅ |
| 35 | kozea__weasyprint-2303 | ✅ | ✅ | ✅ | 3 | ✅ |
| 36 | kozea__weasyprint-2405 | ✅ | ✅ | ✅ | 3 | ✅ |
| 37 | matplotlib__matplotlib-29249 | ✅ | ✅ | ✅ | 3 | ✅ |
| 38 | matplotlib__matplotlib-29258 | ✅ | ✅ | ✅ | 3 | ✅ |
| 39 | matplotlib__matplotlib-29285 | ✅ | ✅ | ✅ | 3 | ✅ |
| 40 | matplotlib__matplotlib-29388 | ✅ | ✅ | ✅ | 3 | ✅ |
| 41 | matplotlib__matplotlib-29537 | ✅ | ✅ | ✅ | 3 | ✅ |
| 42 | matplotlib__matplotlib-29721 | ✅ | ✅ | ✅ | 3 | ✅ |
| 43 | mikedh__trimesh-2363 | ✅ | ✅ | ✅ | 3 | ✅ |
| 44 | pallets__flask-5626 | ✅ | ✅ | ✅ | 3 | ✅ |
| 45 | pallets__flask-5637 | ✅ | ✅ | ✅ | 3 | ✅ |
| 46 | pdm-project__pdm-3255 | ✅ | ✅ | ✅ | 3 | ✅ |
| 47 | pdm-project__pdm-3420 | ✅ | ✅ | ✅ | 3 | ✅ |
| 48 | projectmesa__mesa-2394 | ✅ | ✅ | ✅ | 3 | ✅ |
| 49 | projectmesa__mesa-2632 | ✅ | ✅ | ✅ | 3 | ✅ |
| 50 | pvlib__pvlib-python-2249 | ✅ | ✅ | ✅ | 3 | ✅ |
| 51 | pvlib__pvlib-python-2286 | ✅ | ✅ | ✅ | 3 | ✅ |
| 52 | pvlib__pvlib-python-2341 | ✅ | ✅ | ✅ | 3 | ✅ |
| 53 | pvlib__pvlib-python-2393 | ✅ | ✅ | ✅ | 3 | ✅ |
| 54 | pvlib__pvlib-python-2400 | ✅ | ✅ | ✅ | 3 | ✅ |
| 55 | pybamm-team__pybamm-4644 | ✅ | ✅ | ✅ | 3 | ✅ |
| 56 | pybamm-team__pybamm-4865 | ✅ | ✅ | ✅ | 3 | ✅ |
| 57 | pydata__xarray-9974 | ✅ | ✅ | ✅ | 3 | ✅ |
| 58 | pylint-dev__pylint-10089 | ✅ | ✅ | ✅ | 3 | ✅ |
| 59 | pypa__twine-1225 | ✅ | ✅ | ✅ | 3 | ✅ |
| 60 | python-babel__babel-1141 | ✅ | ✅ | ✅ | 3 | ✅ |
| 61 | python-babel__babel-1163 | ✅ | ✅ | ✅ | 3 | ✅ |
| 62 | python-babel__babel-1194 | ✅ | ✅ | ✅ | 3 | ✅ |
| 63 | python-control__python-control-1111 | ✅ | ✅ | ✅ | 3 | ✅ |
| 64 | pytorch__torchtune-1806 | ✅ | ✅ | ✅ | 3 | ✅ |
| 65 | reflex-dev__reflex-4087 | ✅ | ✅ | ✅ | 3 | ✅ |
| 66 | reflex-dev__reflex-4510 | ✅ | ✅ | ✅ | 3 | ✅ |
| 67 | run-llama__llama_deploy-384 | ✅ | ✅ | ✅ | 3 | ✅ |
| 68 | shapely__shapely-2226 | ✅ | ✅ | ✅ | 3 | ✅ |
| 69 | sissbruecker__linkding-989 | ✅ | ✅ | ✅ | 3 | ✅ |
| 70 | stanfordnlp__dspy-1651 | ✅ | ✅ | ✅ | 3 | ✅ |
| 71 | streamlink__streamlink-6242 | ✅ | ✅ | ✅ | 3 | ✅ |
| 72 | streamlink__streamlink-6361 | ✅ | ✅ | ✅ | 3 | ✅ |
| 73 | streamlink__streamlink-6389 | ✅ | ✅ | ✅ | 3 | ✅ |
| 74 | streamlink__streamlink-6439 | ✅ | ✅ | ✅ | 3 | ✅ |
| 75 | sympy__sympy-27462 | ✅ | ✅ | ✅ | 3 | ✅ |
| 76 | wemake-services__wemake-python-styleguide-3117 | ✅ | ✅ | ✅ | 3 | ✅ |
| 77 | wemake-services__wemake-python-styleguide-3129 | ✅ | ✅ | ✅ | 3 | ✅ |
| 78 | wireservice__csvkit-1274 | ✅ | ✅ | ✅ | 3 | ✅ |
| 79 | yt-dlp__yt-dlp-11425 | ✅ | ✅ | ✅ | 3 | ✅ |
| 80 | yt-dlp__yt-dlp-11880 | ✅ | ✅ | ✅ | 3 | ✅ |

## 3. Resolved by none of the agents (26 tasks)

26 tasks; the gold patch passes for 17 of them.

| # | instance_id | mini-swe-agent_gpt-6.1-sol | tianxicode_deepseek-flash | ami-agent | solved by | gold |
|---|---|---|---|---|---|---|
| 1 | aws-cloudformation__cfn-lint-3798 | ❌ | ❌ | ❌ | 0 | ✅ |
| 2 | aws-cloudformation__cfn-lint-3866 | ❌ | ❌ | ❌ | 0 | ✅ |
| 3 | conan-io__conan-17538 | ❌ | ❌ | ⬜ | 0 | ✅ |
| 4 | cyclotruc__gitingest-134 | ❌ | ❌ | ❌ | 0 | ❌ |
| 5 | huggingface__smolagents-731 | ❌ | ❌ | ❌ | 0 | ❌ |
| 6 | instructlab__instructlab-2572 | ❌ | ❌ | ❌ | 0 | ✅ |
| 7 | instructlab__instructlab-2592 | ❌ | ❌ | ❌ | 0 | ✅ |
| 8 | instructlab__instructlab-2825 | ❌ | ❌ | ❌ | 0 | ✅ |
| 9 | joke2k__faker-2142 | ❌ | ❌ | ❌ | 0 | ✅ |
| 10 | kedro-org__kedro-4580 | ❌ | ❌ | ❌ | 0 | ✅ |
| 11 | matplotlib__matplotlib-29781 | ❌ | ❌ | ❌ | 0 | ✅ |
| 12 | privacyidea__privacyidea-4206 | ❌ | ❌ | ❌ | 0 | ❌ |
| 13 | privacyidea__privacyidea-4223 | ❌ | ❌ | ❌ | 0 | ❌ |
| 14 | privacyidea__privacyidea-4251 | ❌ | ❌ | ❌ | 0 | ✅ |
| 15 | pydata__xarray-9636 | ❌ | ❌ | ❌ | 0 | ✅ |
| 16 | pydata__xarray-9971 | ❌ | ❌ | ⬜ | 0 | ❌ |
| 17 | pypsa__pypsa-1195 | ❌ | ❌ | ❌ | 0 | ❌ |
| 18 | python-telegram-bot__python-telegram-bot-4617 | ❌ | ❌ | ❌ | 0 | ❌ |
| 19 | python-telegram-bot__python-telegram-bot-4673 | ❌ | ❌ | ❌ | 0 | ❌ |
| 20 | reflex-dev__reflex-4711 | ❌ | ❌ | ❌ | 0 | ✅ |
| 21 | reflex-dev__reflex-4720 | ❌ | ❌ | ❌ | 0 | ✅ |
| 22 | run-llama__llama_deploy-458 | ❌ | ❌ | ⬜ | 0 | ✅ |
| 23 | stanford-crfm__helm-3467 | ❌ | ❌ | ❌ | 0 | ✅ |
| 24 | tox-dev__tox-3388 | ❌ | ❌ | ❌ | 0 | ✅ |
| 25 | urllib3__urllib3-3527 | ❌ | ❌ | ❌ | 0 | ❌ |
| 26 | wemake-services__wemake-python-styleguide-3128 | ❌ | ❌ | ❌ | 0 | ✅ |

## 4. mini-swe-agent_gpt-6.1-sol vs the other agents


### 4a. Resolved by tianxicode_deepseek-flash and ami-agent, not by mini-swe-agent_gpt-6.1-sol (53 tasks)

53 tasks; the gold patch passes for 50 of them.

| # | instance_id | mini-swe-agent_gpt-6.1-sol | tianxicode_deepseek-flash | ami-agent | solved by | gold |
|---|---|---|---|---|---|---|
| 1 | beetbox__beets-5457 | ❌ | ✅ | ✅ | 2 | ✅ |
| 2 | conan-io__conan-17102 | ❌ | ✅ | ✅ | 2 | ✅ |
| 3 | conan-io__conan-17117 | ❌ | ✅ | ✅ | 2 | ✅ |
| 4 | conan-io__conan-17123 | ❌ | ✅ | ✅ | 2 | ✅ |
| 5 | conan-io__conan-17129 | ❌ | ✅ | ✅ | 2 | ✅ |
| 6 | conan-io__conan-17266 | ❌ | ✅ | ✅ | 2 | ❌ |
| 7 | conan-io__conan-17302 | ❌ | ✅ | ✅ | 2 | ✅ |
| 8 | conan-io__conan-17382 | ❌ | ✅ | ✅ | 2 | ✅ |
| 9 | conan-io__conan-17517 | ❌ | ✅ | ✅ | 2 | ✅ |
| 10 | conan-io__conan-17520 | ❌ | ✅ | ✅ | 2 | ✅ |
| 11 | conan-io__conan-17917 | ❌ | ✅ | ✅ | 2 | ✅ |
| 12 | conan-io__conan-18028 | ❌ | ✅ | ✅ | 2 | ✅ |
| 13 | conan-io__conan-18037 | ❌ | ✅ | ✅ | 2 | ✅ |
| 14 | cyclotruc__gitingest-115 | ❌ | ✅ | ✅ | 2 | ✅ |
| 15 | deepset-ai__haystack-8799 | ❌ | ✅ | ✅ | 2 | ✅ |
| 16 | deepset-ai__haystack-8940 | ❌ | ✅ | ✅ | 2 | ✅ |
| 17 | deepset-ai__haystack-8992 | ❌ | ✅ | ✅ | 2 | ✅ |
| 18 | deepset-ai__haystack-9066 | ❌ | ✅ | ✅ | 2 | ✅ |
| 19 | delgan__loguru-1297 | ❌ | ✅ | ✅ | 2 | ✅ |
| 20 | delgan__loguru-1306 | ❌ | ✅ | ✅ | 2 | ✅ |
| 21 | dynaconf__dynaconf-1225 | ❌ | ✅ | ✅ | 2 | ✅ |
| 22 | dynaconf__dynaconf-1249 | ❌ | ✅ | ✅ | 2 | ✅ |
| 23 | flexget__flexget-4244 | ❌ | ✅ | ✅ | 2 | ✅ |
| 24 | fonttools__fonttools-3682 | ❌ | ✅ | ✅ | 2 | ✅ |
| 25 | instructlab__instructlab-2548 | ❌ | ✅ | ✅ | 2 | ✅ |
| 26 | ipython__ipython-14798 | ❌ | ✅ | ✅ | 2 | ✅ |
| 27 | ipython__ipython-14838 | ❌ | ✅ | ✅ | 2 | ✅ |
| 28 | jupyterlab__jupyter-ai-1294 | ❌ | ✅ | ✅ | 2 | ✅ |
| 29 | keras-team__keras-21072 | ❌ | ✅ | ✅ | 2 | ✅ |
| 30 | koxudaxi__datamodel-code-generator-2259 | ❌ | ✅ | ✅ | 2 | ✅ |
| 31 | koxudaxi__datamodel-code-generator-2327 | ❌ | ✅ | ✅ | 2 | ✅ |
| 32 | kozea__weasyprint-2398 | ❌ | ✅ | ✅ | 2 | ✅ |
| 33 | modelcontextprotocol__python-sdk-167 | ❌ | ✅ | ✅ | 2 | ✅ |
| 34 | patroni__patroni-3198 | ❌ | ✅ | ✅ | 2 | ✅ |
| 35 | projectmesa__mesa-2418 | ❌ | ✅ | ✅ | 2 | ✅ |
| 36 | projectmesa__mesa-2605 | ❌ | ✅ | ✅ | 2 | ✅ |
| 37 | pvlib__pvlib-python-2291 | ❌ | ✅ | ✅ | 2 | ✅ |
| 38 | pydata__xarray-9586 | ❌ | ✅ | ✅ | 2 | ✅ |
| 39 | pylint-dev__pylint-10044 | ❌ | ✅ | ✅ | 2 | ✅ |
| 40 | pylint-dev__pylint-10062 | ❌ | ✅ | ✅ | 2 | ✅ |
| 41 | python-babel__babel-1179 | ❌ | ✅ | ✅ | 2 | ✅ |
| 42 | reata__sqllineage-661 | ❌ | ✅ | ✅ | 2 | ✅ |
| 43 | reata__sqllineage-694 | ❌ | ✅ | ✅ | 2 | ✅ |
| 44 | reflex-dev__reflex-4266 | ❌ | ✅ | ✅ | 2 | ✅ |
| 45 | reflex-dev__reflex-4563 | ❌ | ✅ | ✅ | 2 | ✅ |
| 46 | run-llama__llama_deploy-330 | ❌ | ✅ | ✅ | 2 | ❌ |
| 47 | run-llama__llama_deploy-356 | ❌ | ✅ | ✅ | 2 | ❌ |
| 48 | shapely__shapely-2224 | ❌ | ✅ | ✅ | 2 | ✅ |
| 49 | sphinx-doc__sphinx-13127 | ❌ | ✅ | ✅ | 2 | ✅ |
| 50 | sphinx-doc__sphinx-13253 | ❌ | ✅ | ✅ | 2 | ✅ |
| 51 | streamlink__streamlink-6381 | ❌ | ✅ | ✅ | 2 | ✅ |
| 52 | wireservice__csvkit-1281 | ❌ | ✅ | ✅ | 2 | ✅ |
| 53 | yt-dlp__yt-dlp-12714 | ❌ | ✅ | ✅ | 2 | ✅ |

### 4b. Resolved by mini-swe-agent_gpt-6.1-sol, by none of the others (5 tasks)

5 tasks; the gold patch passes for 5 of them.

| # | instance_id | mini-swe-agent_gpt-6.1-sol | tianxicode_deepseek-flash | ami-agent | solved by | gold |
|---|---|---|---|---|---|---|
| 1 | aws-cloudformation__cfn-lint-3855 | ✅ | ❌ | ❌ | 1 | ✅ |
| 2 | bridgecrewio__checkov-6895 | ✅ | ❌ | ❌ | 1 | ✅ |
| 3 | hiyouga__llama-factory-7505 | ✅ | ❌ | ⬜ | 1 | ✅ |
| 4 | kubernetes-client__python-2303 | ✅ | ❌ | ❌ | 1 | ✅ |
| 5 | privacyidea__privacyidea-4233 | ✅ | ❌ | ❌ | 1 | ✅ |

## 5. tianxicode_deepseek-flash vs ami-agent


### 5a. Resolved by tianxicode_deepseek-flash, not by ami-agent (80 tasks)

80 tasks; the gold patch passes for 78 of them.

| # | instance_id | mini-swe-agent_gpt-6.1-sol | tianxicode_deepseek-flash | ami-agent | solved by | gold |
|---|---|---|---|---|---|---|
| 1 | aiogram__aiogram-1594 | ❌ | ✅ | ❌ | 1 | ✅ |
| 2 | arviz-devs__arviz-2413 | ❌ | ✅ | ❌ | 1 | ✅ |
| 3 | aws-cloudformation__cfn-lint-3749 | ❌ | ✅ | ❌ | 1 | ✅ |
| 4 | beetbox__beets-5682 | ❌ | ✅ | ❌ | 1 | ✅ |
| 5 | conan-io__conan-17092 | ❌ | ✅ | ❌ | 1 | ✅ |
| 6 | conan-io__conan-17132 | ❌ | ✅ | ❌ | 1 | ✅ |
| 7 | conan-io__conan-17366 | ❌ | ✅ | ❌ | 1 | ✅ |
| 8 | conan-io__conan-17514 | ❌ | ✅ | ❌ | 1 | ✅ |
| 9 | conan-io__conan-17708 | ❌ | ✅ | ❌ | 1 | ✅ |
| 10 | conan-io__conan-17725 | ❌ | ✅ | ❌ | 1 | ✅ |
| 11 | conan-io__conan-17781 | ❌ | ✅ | ❌ | 1 | ✅ |
| 12 | conan-io__conan-17819 | ❌ | ✅ | ❌ | 1 | ✅ |
| 13 | conan-io__conan-17967 | ✅ | ✅ | ⬜ | 2 | ✅ |
| 14 | deepset-ai__haystack-8489 | ✅ | ✅ | ❌ | 2 | ✅ |
| 15 | deepset-ai__haystack-8525 | ❌ | ✅ | ❌ | 1 | ✅ |
| 16 | deepset-ai__haystack-8619 | ✅ | ✅ | ❌ | 2 | ✅ |
| 17 | deepset-ai__haystack-8879 | ❌ | ✅ | ❌ | 1 | ✅ |
| 18 | deepset-ai__haystack-8981 | ❌ | ✅ | ❌ | 1 | ✅ |
| 19 | deepset-ai__haystack-8993 | ❌ | ✅ | ❌ | 1 | ✅ |
| 20 | deepset-ai__haystack-9027 | ❌ | ✅ | ❌ | 1 | ✅ |
| 21 | dynaconf__dynaconf-1238 | ❌ | ✅ | ❌ | 1 | ✅ |
| 22 | encode__starlette-2812 | ✅ | ✅ | ❌ | 2 | ✅ |
| 23 | facebookresearch__hydra-3005 | ❌ | ✅ | ❌ | 1 | ✅ |
| 24 | falconry__falcon-2366 | ✅ | ✅ | ❌ | 2 | ✅ |
| 25 | instructlab__instructlab-2585 | ❌ | ✅ | ❌ | 1 | ✅ |
| 26 | instructlab__instructlab-2886 | ❌ | ✅ | ❌ | 1 | ✅ |
| 27 | instructlab__instructlab-2927 | ❌ | ✅ | ❌ | 1 | ✅ |
| 28 | jazzband__tablib-613 | ✅ | ✅ | ❌ | 2 | ✅ |
| 29 | jupyterlab__jupyter-ai-1022 | ❌ | ✅ | ❌ | 1 | ✅ |
| 30 | jupyterlab__jupyter-ai-1125 | ❌ | ✅ | ⚠️ | 1 | ✅ |
| 31 | keras-team__keras-20396 | ❌ | ✅ | ❌ | 1 | ✅ |
| 32 | keras-team__keras-20534 | ❌ | ✅ | ❌ | 1 | ✅ |
| 33 | keras-team__keras-20880 | ✅ | ✅ | ❌ | 2 | ✅ |
| 34 | kozea__weasyprint-2387 | ❌ | ✅ | ❌ | 1 | ✅ |
| 35 | matplotlib__matplotlib-28933 | ❌ | ✅ | ❌ | 1 | ✅ |
| 36 | matplotlib__matplotlib-29007 | ❌ | ✅ | ❌ | 1 | ✅ |
| 37 | matplotlib__matplotlib-29431 | ❌ | ✅ | ❌ | 1 | ✅ |
| 38 | matplotlib__matplotlib-29486 | ✅ | ✅ | ❌ | 2 | ✅ |
| 39 | matplotlib__matplotlib-29689 | ❌ | ✅ | ❌ | 1 | ✅ |
| 40 | modelcontextprotocol__python-sdk-222 | ❌ | ✅ | ❌ | 1 | ✅ |
| 41 | pdm-project__pdm-3237 | ❌ | ✅ | ❌ | 1 | ✅ |
| 42 | pdm-project__pdm-3250 | ❌ | ✅ | ❌ | 1 | ✅ |
| 43 | pdm-project__pdm-3314 | ❌ | ✅ | ❌ | 1 | ✅ |
| 44 | pdm-project__pdm-3374 | ❌ | ✅ | ❌ | 1 | ✅ |
| 45 | pdm-project__pdm-3419 | ❌ | ✅ | ⬜ | 1 | ✅ |
| 46 | projectmesa__mesa-2523 | ✅ | ✅ | ❌ | 2 | ✅ |
| 47 | pvlib__pvlib-python-2292 | ✅ | ✅ | ❌ | 2 | ✅ |
| 48 | pydata__xarray-10076 | ✅ | ✅ | ⬜ | 2 | ❌ |
| 49 | pydata__xarray-9760 | ❌ | ✅ | ❌ | 1 | ✅ |
| 50 | pydata__xarray-9765 | ❌ | ✅ | ❌ | 1 | ❌ |
| 51 | pylint-dev__pylint-10097 | ❌ | ✅ | ❌ | 1 | ✅ |
| 52 | pylint-dev__pylint-10240 | ✅ | ✅ | ❌ | 2 | ✅ |
| 53 | python-babel__babel-1164 | ❌ | ✅ | ❌ | 1 | ✅ |
| 54 | python-control__python-control-1064 | ❌ | ✅ | ❌ | 1 | ✅ |
| 55 | python-control__python-control-1142 | ❌ | ✅ | ❌ | 1 | ✅ |
| 56 | pytorch__torchtune-2066 | ❌ | ✅ | ❌ | 1 | ✅ |
| 57 | pytorch__torchtune-2139 | ❌ | ✅ | ❌ | 1 | ✅ |
| 58 | qtile__qtile-5154 | ✅ | ✅ | ❌ | 2 | ✅ |
| 59 | reflex-dev__reflex-4129 | ❌ | ✅ | ❌ | 1 | ✅ |
| 60 | reflex-dev__reflex-4347 | ❌ | ✅ | ❌ | 1 | ✅ |
| 61 | reflex-dev__reflex-4371 | ✅ | ✅ | ⚠️ | 2 | ✅ |
| 62 | reflex-dev__reflex-4427 | ❌ | ✅ | ❌ | 1 | ✅ |
| 63 | reflex-dev__reflex-4717 | ❌ | ✅ | ❌ | 1 | ✅ |
| 64 | reflex-dev__reflex-5039 | ❌ | ✅ | ⚠️ | 1 | ✅ |
| 65 | run-llama__llama_deploy-372 | ❌ | ✅ | ⬜ | 1 | ✅ |
| 66 | run-llama__llama_deploy-397 | ✅ | ✅ | ❌ | 2 | ✅ |
| 67 | run-llama__llama_deploy-399 | ❌ | ✅ | ❌ | 1 | ✅ |
| 68 | run-llama__llama_deploy-438 | ❌ | ✅ | ❌ | 1 | ✅ |
| 69 | scrapy-plugins__scrapy-splash-324 | ✅ | ✅ | ❌ | 2 | ✅ |
| 70 | shapely__shapely-2255 | ✅ | ✅ | ⬜ | 2 | ✅ |
| 71 | sissbruecker__linkding-971 | ❌ | ✅ | ❌ | 1 | ✅ |
| 72 | sissbruecker__linkding-984 | ✅ | ✅ | ❌ | 2 | ✅ |
| 73 | sissbruecker__linkding-999 | ❌ | ✅ | ❌ | 1 | ✅ |
| 74 | sphinx-doc__sphinx-12975 | ❌ | ✅ | ❌ | 1 | ✅ |
| 75 | sphinx-doc__sphinx-13200 | ❌ | ✅ | ❌ | 1 | ✅ |
| 76 | sphinx-doc__sphinx-13261 | ✅ | ✅ | ❌ | 2 | ✅ |
| 77 | sphinx-doc__sphinx-13318 | ❌ | ✅ | ❌ | 1 | ✅ |
| 78 | stanfordnlp__dspy-1801 | ❌ | ✅ | ❌ | 1 | ✅ |
| 79 | streamlink__streamlink-6338 | ❌ | ✅ | ❌ | 1 | ✅ |
| 80 | yt-dlp__yt-dlp-12684 | ❌ | ✅ | ❌ | 1 | ✅ |

### 5b. Resolved by ami-agent, not by tianxicode_deepseek-flash (56 tasks)

56 tasks; the gold patch passes for 44 of them.

| # | instance_id | mini-swe-agent_gpt-6.1-sol | tianxicode_deepseek-flash | ami-agent | solved by | gold |
|---|---|---|---|---|---|---|
| 1 | aws-cloudformation__cfn-lint-3764 | ❌ | ❌ | ✅ | 1 | ✅ |
| 2 | aws-cloudformation__cfn-lint-3767 | ✅ | ❌ | ✅ | 2 | ✅ |
| 3 | aws-cloudformation__cfn-lint-3768 | ❌ | ❌ | ✅ | 1 | ✅ |
| 4 | aws-cloudformation__cfn-lint-3770 | ❌ | ❌ | ✅ | 1 | ✅ |
| 5 | aws-cloudformation__cfn-lint-3779 | ❌ | ❌ | ✅ | 1 | ✅ |
| 6 | aws-cloudformation__cfn-lint-3789 | ❌ | ❌ | ✅ | 1 | ✅ |
| 7 | aws-cloudformation__cfn-lint-3805 | ❌ | ❌ | ✅ | 1 | ✅ |
| 8 | aws-cloudformation__cfn-lint-3817 | ✅ | ❌ | ✅ | 2 | ✅ |
| 9 | aws-cloudformation__cfn-lint-3821 | ✅ | ❌ | ✅ | 2 | ✅ |
| 10 | aws-cloudformation__cfn-lint-3854 | ✅ | ❌ | ✅ | 2 | ✅ |
| 11 | aws-cloudformation__cfn-lint-3856 | ❌ | ❌ | ✅ | 1 | ✅ |
| 12 | aws-cloudformation__cfn-lint-3862 | ❌ | ❌ | ✅ | 1 | ✅ |
| 13 | aws-cloudformation__cfn-lint-3875 | ✅ | ❌ | ✅ | 2 | ✅ |
| 14 | aws-cloudformation__cfn-lint-3890 | ✅ | ❌ | ✅ | 2 | ✅ |
| 15 | aws-cloudformation__cfn-lint-3947 | ❌ | ❌ | ✅ | 1 | ✅ |
| 16 | aws-cloudformation__cfn-lint-3982 | ✅ | ❌ | ✅ | 2 | ✅ |
| 17 | aws-cloudformation__cfn-lint-4002 | ✅ | ❌ | ✅ | 2 | ✅ |
| 18 | aws-cloudformation__cfn-lint-4009 | ❌ | ❌ | ✅ | 1 | ✅ |
| 19 | aws-cloudformation__cfn-lint-4016 | ❌ | ❌ | ✅ | 1 | ✅ |
| 20 | aws-cloudformation__cfn-lint-4023 | ✅ | ❌ | ✅ | 2 | ✅ |
| 21 | aws-cloudformation__cfn-lint-4032 | ✅ | ❌ | ✅ | 2 | ✅ |
| 22 | aws-cloudformation__cfn-lint-4051 | ❌ | ❌ | ✅ | 1 | ✅ |
| 23 | beeware__briefcase-2088 | ✅ | ❌ | ✅ | 2 | ✅ |
| 24 | beeware__briefcase-2214 | ❌ | ❌ | ✅ | 1 | ✅ |
| 25 | bridgecrewio__checkov-6893 | ❌ | ❌ | ✅ | 1 | ❌ |
| 26 | bridgecrewio__checkov-7002 | ✅ | ❌ | ✅ | 2 | ✅ |
| 27 | falconry__falcon-2419 | ❌ | ❌ | ✅ | 1 | ✅ |
| 28 | fonttools__fonttools-3726 | ❌ | ❌ | ✅ | 1 | ✅ |
| 29 | geopandas__geopandas-3471 | ❌ | ❌ | ✅ | 1 | ❌ |
| 30 | huggingface__smolagents-285 | ❌ | ❌ | ✅ | 1 | ❌ |
| 31 | huggingface__smolagents-405 | ❌ | ❌ | ✅ | 1 | ❌ |
| 32 | huggingface__smolagents-843 | ❌ | ❌ | ✅ | 1 | ❌ |
| 33 | instructlab__instructlab-2526 | ✅ | ❌ | ✅ | 2 | ✅ |
| 34 | instructlab__instructlab-2540 | ❌ | ❌ | ✅ | 1 | ✅ |
| 35 | instructlab__instructlab-3060 | ✅ | ❌ | ✅ | 2 | ✅ |
| 36 | instructlab__instructlab-3118 | ✅ | ❌ | ✅ | 2 | ✅ |
| 37 | joke2k__faker-2162 | ❌ | ❌ | ✅ | 1 | ✅ |
| 38 | kedro-org__kedro-4387 | ❌ | ❌ | ✅ | 1 | ✅ |
| 39 | kedro-org__kedro-4406 | ❌ | ❌ | ✅ | 1 | ❌ |
| 40 | kedro-org__kedro-4408 | ❌ | ❌ | ✅ | 1 | ❌ |
| 41 | kedro-org__kedro-4427 | ❌ | ❌ | ✅ | 1 | ❌ |
| 42 | mikedh__trimesh-2354 | ❌ | ❌ | ✅ | 1 | ✅ |
| 43 | privacyidea__privacyidea-4226 | ❌ | ❌ | ✅ | 1 | ❌ |
| 44 | pybamm-team__pybamm-4816 | ✅ | ❌ | ✅ | 2 | ✅ |
| 45 | pypsa__pypsa-1091 | ❌ | ❌ | ✅ | 1 | ❌ |
| 46 | pypsa__pypsa-1112 | ❌ | ❌ | ✅ | 1 | ❌ |
| 47 | pypsa__pypsa-1172 | ✅ | ❌ | ✅ | 2 | ✅ |
| 48 | python-telegram-bot__python-telegram-bot-4626 | ❌ | ❌ | ✅ | 1 | ❌ |
| 49 | sissbruecker__linkding-995 | ✅ | ❌ | ✅ | 2 | ✅ |
| 50 | stanfordnlp__dspy-1609 | ❌ | ❌ | ✅ | 1 | ✅ |
| 51 | stanfordnlp__dspy-1741 | ❌ | ❌ | ✅ | 1 | ✅ |
| 52 | streamlink__streamlink-6328 | ❌ | ❌ | ✅ | 1 | ✅ |
| 53 | theoehrly__fast-f1-699 | ✅ | ❌ | ✅ | 2 | ✅ |
| 54 | tox-dev__tox-3409 | ❌ | ❌ | ✅ | 1 | ✅ |
| 55 | wemake-services__wemake-python-styleguide-3114 | ❌ | ❌ | ✅ | 1 | ✅ |
| 56 | wemake-services__wemake-python-styleguide-3195 | ❌ | ❌ | ✅ | 1 | ✅ |
