# PatchDiffTest module

Differential test generation for pairs of patches, as specified in [`Design.md`](Design.md). The module reads only
the SWE-bench-Live dataset, the agents' prediction files and [`config.yaml`](config.yaml); everything else is written
by its five stages to `results/`.

## Running it

From the repository root, in the project's virtual environment (mini-SWE-agent installed with `pip install -e .`),
on a machine with Docker and access to the SWE-bench-Live images. Stage 4 needs the model's API key (for
`openai/gpt-6.1-sol`, `OPENAI_API_KEY`). Stages 2, 3 and 5 clone each task's repository at its `base_commit` into
`data/repos/` (not committed).

```bash
M=main_experiment/differential_test_generation/PatchDiffTest
python $M/run.py prepare                     # 1 · patches/, pairs.csv
python $M/run.py static                      # 2 · static_pairs.csv, changed_functions.csv
python $M/run.py baseline --workers 12       # 3 · Docker: benchmark.csv, roles.csv, targets.csv, devsuite/, ...
python $M/run.py generate --workers 12       # 4 · Docker + LLM: generation/, runs.csv
python $M/run.py validate --workers 8        # 5 · Docker: tests.csv, coverage.csv, pair_results.csv
```

Stages 3-5 run one job per container in parallel (stage 3: three benchmark runs and four developer-suite runs per
task; stages 4 and 5: one job per pair). `--workers` sets how many containers run at once (default: `workers` in
`config.yaml`, 8); each container gets 4 CPUs and 16 GB. Stage 5 measures stability over ten runs, so give it fewer
workers than the machine has cores divided by 4, to keep timing-dependent tests from becoming flaky through load. On a
terminal a live panel shows progress, result counts and the running jobs; in a log file each finished job is one
line. A job that fails is counted as `error` and written to `results/errors_stage<N>.txt`; the others go on, and
rerunning the stage retries only the unfinished jobs. Ctrl-C removes the containers of the run (labelled
`patchdifftest=1`).

`--only <instance_id>` (repeatable) limits a stage to some tasks; finished work is skipped unless `--force`. Stages 1
and 2 rewrite their files for the selected tasks only, so run them for all tasks before the full run of stages 3–5.
The summaries of stages 3–5 (`benchmark.csv`, `roles.csv`, `targets.csv`, `runs.csv`, `tests.csv`, `coverage.csv`,
`pair_results.csv`, ...) always cover every finished task or pair, also after a run with `--only`.
`generate --prompts-only` writes the prompts without running the agent, to inspect them first.
`python -m pytest $M/tests` runs the module's tests (no Docker needed).

## Layout

| Path | Content |
|---|---|
| `Design.md`, `make_figures.py`, `figures/`, `references/` | the design, its figures and the cited papers |
| `config.yaml` | settings (Design.md, Section 8) |
| `run.py` | command line: one command per stage |
| `prompts/` | the prompt: templates of version `v1` in `v1/`, its design in `README.md`, the text in `prompt.md`, a rendered example |
| `patchdifftest/common.py` | configuration, dataset, diff and repository helpers |
| `patchdifftest/normalize.py` | normalization of agent patches (stage 1) |
| `patchdifftest/static.py` | Type-1 identity and changed functions (stage 2) |
| `patchdifftest/traces.py` | trace decorators, entry points, example tests (stage 3b) |
| `patchdifftest/box.py` | containers: rebuild, the pair container, network cut |
| `patchdifftest/marks.py` | marks of differing tests (stage 5) |
| `patchdifftest/display.py` | progress panel and parallel jobs (stages 3–5) |
| `patchdifftest/stage1_prepare.py` … `stage5_validate.py` | the five stages |
| `patchdifftest/container/` | scripts copied into each container: `dt_difftest.py` (the `difftest` command), `dt_plugin.py` (pytest plugin), `dt_trace.py` (trace decorator), `dt_validity.py` (rules V1–V3) |
| `tests/` | tests of the parts that run without Docker |

## Notes for the run

- Every container runs the task's `rebuild_cmds` once with network access (they install pinned packages and set up
  the clock or users), and its pytest command once with `--version`, so that runners managing an environment (`uv run`,
  `hatch run`, `pdm run`) build it while the network is there; `UV_NO_SYNC=1` keeps `uv run` from re-syncing later.
  Stages 3b, 4 and 5 then cut the network with `docker network disconnect` before tests or the agent run.
- A developer-suite run is limited to `suite_timeout`; at the limit pytest gets SIGINT and still writes the outcomes of
  the tests it finished (`interrupted: true` in `meta.json`). A run that ends without outcomes (killed, or cancelled
  with Ctrl-C) is an error and is retried the next time the stage runs. Stage 3a follows the benchmark: patch, `test_patch`, `rebuild_cmds`, `test_cmds`, with the benchmark's
  pytest log parser.
- Commands run with mini-SWE-agent's SWE-bench shell settings (`bash -c`, `BASH_ENV` for the image's conda
  environment), in all stages.
- Generated tests run with the pytest part of the task's first test command, cut from its text so that environment
  assignments, `runuser` and `poetry run`/`pdm run`/`hatch run` wrappers are kept (`common.runner`).
- Stage 3 runs seven containers per task (three benchmark runs, four developer-suite runs), 210 jobs for 30 tasks;
  a slow suite occupies one worker, not a whole task's runs.
