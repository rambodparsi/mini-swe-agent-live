# Patches

The four patches submitted for each of the 10 sampled tasks, one folder per task, taken unchanged from `agent_runs/<agent>/preds/preds.json` (field `model_patch`). These are the same patches that PatchDiff_exp compared. `deepset-ai__haystack-8725` is included although it was dropped before test generation, because its three agent patches are identical.

| Agent | File name | Source |
| --- | --- | --- |
| gold | `gold_patch.diff` | `agent_runs/gold_patch`: the upstream fix, without its test files |
| ami | `ami-agent.diff` | `agent_runs/ami-agent` |
| mini | `mini-swe-agent_gpt-6.1-sol.diff` | `agent_runs/mini-swe-agent_gpt-6.1-sol` |
| tianxi | `tianxicode_deepseek-flash.diff` | `agent_runs/tianxicode_deepseek-flash` |

Each task folder has a README listing the files each patch changes, with lines added and removed. GitHub shows `.diff` files with red and green highlighting.

| Task | gold | ami | mini | tianxi |
| --- | --- | --- | --- | --- |
| [conan-io__conan-17183](conan-io__conan-17183/README.md) | 1 file, +24 −22 | 1 file, +22 −12 | 1 file, +4 −4 | 1 file, +24 −22 |
| [matplotlib__matplotlib-29258](matplotlib__matplotlib-29258/README.md) | 1 file, +4 −0 | 2 files, +118 −95 | 1 file, +5 −0 | 1 file, +4 −0 |
| [pdm-project__pdm-3255](pdm-project__pdm-3255/README.md) | 2 files, +3 −1 | 1 file, +6 −3 | 1 file, +5 −3 | 1 file, +6 −3 |
| [sissbruecker__linkding-989](sissbruecker__linkding-989/README.md) | 1 file, +13 −0 | 1 file, +11 −0 | 1 file, +19 −0 | 2 files, +15 −2 |
| [pvlib__pvlib-python-2249](pvlib__pvlib-python-2249/README.md) | 2 files, +11 −2 | 1 file, +4 −2 | 1 file, +9 −5 | 1 file, +4 −2 |
| [pybamm-team__pybamm-4644](pybamm-team__pybamm-4644/README.md) | 5 files, +5 −8 | 1 file, +1 −0 | 1 file, +4 −0 | 3 files, +4 −2 |
| [yt-dlp__yt-dlp-11425](yt-dlp__yt-dlp-11425/README.md) | 1 file, +35 −15 | 1 file, +28 −13 | 1 file, +33 −15 | 1 file, +35 −15 |
| [deepset-ai__haystack-8725](deepset-ai__haystack-8725/README.md) | 2 files, +5 −29 | 1 file, +0 −29 | 1 file, +0 −29 | 1 file, +0 −29 |
| [amoffat__sh-744](amoffat__sh-744/README.md) | 1 file, +4 −1 | 1 file, +2 −0 | 1 file, +2 −0 | 1 file, +7 −1 |
| [wireservice__csvkit-1274](wireservice__csvkit-1274/README.md) | 3 files, +10 −2 | 1 file, +7 −0 | 1 file, +7 −1 | 3 files, +10 −2 |
