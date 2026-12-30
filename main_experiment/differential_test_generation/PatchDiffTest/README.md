# PatchDiffTest module

Differential test generation for pairs of patches, as specified in [`Design.md`](Design.md). The module reads only
the SWE-bench-Live dataset, the agents' prediction files and [`config.yaml`](config.yaml); everything else is written
by its five stages to the folder of a run, `runs/<sample set>/<run>/`.

## Running it

From the repository root, in the project's virtual environment (mini-SWE-agent installed with `pip install -e .`),
on a machine with Docker and access to the SWE-bench-Live images. Stage 4 needs the model's API key (for
`openai/gpt-6.1-sol`, `OPENAI_API_KEY`). Stages 2, 3 and 5 clone each task's repository at its `base_commit` into
`data/repos/` (not committed).

```bash
M=main_experiment/differential_test_generation/PatchDiffTest
python $M/run.py new                         # a new run folder: runs/<sample set>/run_<N>/
python $M/run.py prepare                     # 1 · patches/, pairs.csv
python $M/run.py static                      # 2 · static_pairs.csv, changed_functions.csv
python $M/run.py baseline --workers 8        # 3 · Docker: benchmark.csv, roles.csv, targets.csv, devsuite/, ...
python $M/run.py generate --workers 12       # 4 · Docker + LLM: generation/, runs.csv
python $M/run.py validate --workers 8        # 5 · Docker: tests.csv, coverage.csv, pair_results.csv
python $M/run.py report                      # SUMMARY.md and figures/: time, tokens and cost, results
```

### Sample sets and runs

Every set of tasks (the `instances` file of `config.yaml`) has its own folder under `runs/`, named by its number of
tasks and a hash of their ids, e.g. `runs/sample30_569ea3/`, with `set.json` and `samples.csv` (one row per task: its
dataset facts and the columns of the sampling table, prefixed `sampling_`). Every run of the set is a folder in it:
`run_1`, `run_2`, ... (the first run of `sample30_569ea3`, made while the module was finished, is `dry-run`). A new
list of tasks gives a new set folder, whose first run is `run_1`.

`new` makes the next run folder and copies the config, the task list and `samples.csv` into it; the stages then read
the run's own copies, so a later change of `config.yaml` does not change a run that has started. The stage commands
work on the latest run of the set; `--run run_2` picks another, `--run <set>/<run>` one of another set.

Stage 3 has no LLM and takes the longest (in the dry-run, 31.5 hours of container time for the developer suites
of 30 tasks). When an earlier run of the set
has finished stage 3 with the same inputs (tasks, dataset fields, patches, seed, target limits, container settings;
`stage3_fingerprint` in `run.json`), `new` asks on the terminal whether to reuse its stage 3 results; it warns when
the stage-3 code has changed since. Answering yes copies them (identical files cost no space in git), and `baseline`
then only rebuilds its summaries; no, the default, runs stage 3 again. Without a terminal it does not ask: pass
`--reuse-baseline` or `--no-reuse-baseline`.

### Records

| File | Content |
|---|---|
| `run.json` | set, run, date, commit, model, stage-3 fingerprint, reused stage 3, and every invocation of every stage: start, end, seconds, workers, jobs, skipped, errors, `--only`, finished or interrupted |
| `timing.csv` | one row per job of stages 3–5 (a benchmark or developer-suite run, an agent run, a validation): start, end, seconds, result; stage 4 rows also api_calls, prompt_tokens, cached_tokens, completion_tokens, reasoning_tokens and cost. A rerun of a job replaces its row |
| `runs.csv` | the same tokens and cost per pair, with verdict, steps and seconds |
| `SUMMARY.md`, `figures/` | written by `report`: wall and container time per stage, time per task, tokens and cost, roles, pair results, generated tests, coverage |

### Workers, errors and partial runs

Stages 3-5 run one job per container in parallel (stage 3: three benchmark runs and four developer-suite runs per
task; stages 4 and 5: one job per pair). `--workers` sets how many containers run at once (default: `workers` in
`config.yaml`, 8); each container gets 4 CPUs and 16 GB. Stage 5 measures stability over ten runs, so give it fewer
workers than the machine has cores divided by 4, to keep timing-dependent tests from becoming flaky through load.
The same holds for stage 3: with 12 workers on 32 cores (48 CPUs asked for), run_1's developer suites ran 1.3 times
slower than the dry-run's (median), the longest ones three times slower, and privacyidea-4233 reached the 4-hour limit.
A benchmark run that reaches the time limit is an error and is retried, since its unfinished tests would count as
failed. Jobs are started round-robin by task, so the seven containers of one task do not run side by side: six
privacyidea-4233 containers at once each took over 4 hours, where one alone takes about 1¼ hours. Round-robin alone does not keep
long jobs of one task apart, so at most `max_jobs_per_task` (2) jobs of one task run at once, in every stage.
- In a developer-suite run each test is limited to `suite_test_timeout` (30 min): a test that hangs (keras-21072's
  multiprocessing test froze in three runs) then ends as an error, and the suite goes on, instead of holding the run
  until its 4-hour limit. On a
terminal a live panel shows progress, result counts and the running jobs; in a log file each finished job is one
line. A job that fails is counted as `error` and written to `errors_stage<N>.txt` in the run folder (in stage 4 also an
agent run in which the model never answered, e.g. because the API refused for quota or key); the others go on,
and rerunning the stage retries only the unfinished jobs. Ctrl-C removes the containers of the run (labelled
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
| `run.py` | command line: `new`, one command per stage, `report` |
| `runs/` | one folder per sample set, one per run in it (see above) |
| `prompts/` | the prompt: templates of version `v1` in `v1/`, its design in `README.md`, the text in `prompt.md`, a rendered example |
| `patchdifftest/common.py` | configuration, dataset, diff and repository helpers |
| `patchdifftest/normalize.py` | normalization of agent patches (stage 1) |
| `patchdifftest/static.py` | Type-1 identity and changed functions (stage 2) |
| `patchdifftest/traces.py` | trace decorators, entry points, example tests (stage 3b) |
| `patchdifftest/box.py` | containers: rebuild, the pair container, network cut |
| `patchdifftest/marks.py` | marks of differing tests (stage 5) |
| `patchdifftest/display.py` | progress panel and parallel jobs (stages 3–5), with their rows of `timing.csv` |
| `patchdifftest/runs.py` | sample sets, run folders, stage-3 fingerprint and reuse, `run.json`, `timing.csv` |
| `patchdifftest/report.py` | `SUMMARY.md` and figures of a run |
| `patchdifftest/stage1_prepare.py` … `stage5_validate.py` | the five stages |
| `patchdifftest/container/` | scripts copied into each container: `dt_difftest.py` (the `difftest` command), `dt_plugin.py` (pytest plugin), `dt_trace.py` (trace decorator), `dt_validity.py` (rules V1–V3) |
| `tests/` | tests of the parts that run without Docker |

## Notes for the run

- Every container runs the task's `rebuild_cmds` once with network access (they install pinned packages and set up
  the clock or users), and its pytest command once with `--version`, so that runners managing an environment (`uv run`,
  `hatch run`, `pdm run`) build it while the network is there; `UV_NO_SYNC=1` keeps `uv run` from re-syncing later.
  Stages 3b, 4 and 5 then cut the network with `docker network disconnect` before tests or the agent run.
- Benchmark tests that fail under the gold patch are left out of the pass check of all three patches; when more
  than `max_gold_failures` (5) fail, the gold run is treated as a broken environment: it counts as an error and is
  retried the next time the stage runs (privacyidea-4233 once failed 1,781 tests this way).
- A developer-suite run is limited to `suite_timeout`; at the limit pytest gets SIGINT and still writes the outcomes of
  the tests it finished (`interrupted: true` in `meta.json`). The plugin also writes each outcome as soon as the test
  ends, so a run that is killed (a test hangs past the limit and ignores SIGINT, as a keras multiprocessing test did)
  keeps the outcomes of the tests it finished (`killed: true`). A run in which no test finished, or one cancelled with
  Ctrl-C, is an error and is retried the next time the stage runs. Stage 3a follows the benchmark: patch, `test_patch`, `rebuild_cmds`, `test_cmds`, with the benchmark's
  pytest log parser.
- Commands run with mini-SWE-agent's SWE-bench shell settings (`bash -c`, `BASH_ENV` for the image's conda
  environment), in all stages.
- Generated tests run with the pytest part of the first command in `test_cmds` that runs pytest or an environment's
  runner (some tasks start with `cat ./scripts/test.sh`), cut from its text so that environment assignments,
  `runuser` and `poetry run`/`pdm run`/`uv run`/`hatch run` wrappers are kept (`common.task_runner`, `common.runner`).
- Stage 3 runs seven containers per task (three benchmark runs, four developer-suite runs), 210 jobs for 30 tasks;
  a slow suite occupies one worker, not a whole task's runs.
