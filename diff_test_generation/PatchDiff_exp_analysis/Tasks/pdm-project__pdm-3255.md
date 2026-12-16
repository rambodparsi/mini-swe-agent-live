# pdm-project__pdm-3255

Bug, 204 words · [pdm-project/pdm](https://github.com/pdm-project/pdm) · issue [#3254](https://github.com/pdm-project/pdm/issues/3254) · PR [#3255](https://github.com/pdm-project/pdm/pull/3255)

Source: the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`. Field definitions and the cross-task table are in [Task_content_summary.md](Task_content_summary.md).

- **Summary:** PDM ignores `no_proxy` when `all_proxy` is set.
- **Reproduction / failing test:** runnable commands (`export all_proxy=…`, `export no_proxy=pypi.org`, `pdm init`, `pdm add bitarray`) with the `Connection refused` output.
- **Current behaviour:** "PDM attempts to use proxy for pypi.org even though it is listed in `no_proxy`."
- **Expected behaviour:** "PDM should not use proxy for pypi.org when it is listed in `no_proxy`."
- **Location hints:** none in the code; only the environment variables.
- **Suggested fix:** none.
- **Scope:** clear.
