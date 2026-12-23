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
python $M/run.py baseline --workers 4        # 3 · Docker: benchmark.csv, roles.csv, targets.csv, devsuite/, ...
python $M/run.py generate --workers 4        # 4 · Docker + LLM: generation/, runs.csv
python $M/run.py validate --workers 4        # 5 · Docker: tests.csv, coverage.csv, pair_results.csv
```

`--only <instance_id>` (repeatable) limits a stage to some tasks; finished work is skipped unless `--force`. Stages 1
and 2 rewrite their files for the selected tasks only, so run them for all tasks before the full run of stages 3–5.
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
| `patchdifftest/stage1_prepare.py` … `stage5_validate.py` | the five stages |
| `patchdifftest/container/` | scripts copied into each container: `dt_difftest.py` (the `difftest` command), `dt_plugin.py` (pytest plugin), `dt_trace.py` (trace decorator), `dt_validity.py` (rules V1–V3) |
| `tests/` | tests of the parts that run without Docker |

## Notes for the run

- Every container runs the task's `rebuild_cmds` once with network access (they install pinned packages and set up
  the clock or users), then stages 3b, 4 and 5 cut the network with `docker network disconnect` before tests or the
  agent run. Stage 3a follows the benchmark: patch, `test_patch`, `rebuild_cmds`, `test_cmds`, with the benchmark's
  pytest log parser.
- Commands run with mini-SWE-agent's SWE-bench shell settings (`bash -c`, `BASH_ENV` for the image's conda
  environment), in all stages.
- Generated tests run with the pytest part of the task's first test command, cut from its text so that environment
  assignments, `runuser` and `poetry run`/`pdm run`/`hatch run` wrappers are kept (`common.runner`).
- Stage 3 runs the developer suite four times per task (base, gold, mini, ami); with `--workers 4`, plan for about
  as long as the benchmark evaluation of three runs.
