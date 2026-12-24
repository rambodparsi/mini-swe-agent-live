# PatchDiffTest sample30_569ea3 / dry-run
Run made 2026-12-22 from commit `14c1e67`; model `openai/gpt-6.1-sol`. 30 tasks, 90 pairs.

Dry run. Stages 3-5 ran on 22-24 Dec 2026 while the module was being finished: fixes made during the run (trace budget, suite time limit, uv warm-up, safe.directory, environment-failure rule, runner of koxudaxi-2259) led to reruns of the affected jobs. Its results were moved here from results/ afterwards. Wall times of the stages were not recorded; timing.csv has the job times that were (stage 3b runs and stage 4 runs) and the tokens and cost of every agent run, taken from the trajectories.

## Time

| Stage | Invocations | Wall time | Jobs timed | Container time | Median job | Longest job |
|---|---|---|---|---|---|---|
| 1 · Prepare | – | not recorded | – | – | – | – |
| 2 · Static check | – | not recorded | – | – | – | – |
| 3 · Baseline runs | – | not recorded | 120 | 31.5 h | 2.4 min | 2.0 h |
| 4 · Generate | – | not recorded | 90 | 5.6 h | 2.7 min | 14.3 min |
| 5 · Validate | – | not recorded | – | – | – | – |

Wall time is the time from start to end of each invocation of the stage, summed over invocations; container time sums the jobs, which run in parallel.

Per task, stages 3-5 together: median 23.3 min, longest conan-io__conan-17366 (8.1 h), conan-io__conan-17301 (7.9 h), privacyidea__privacyidea-4233 (5.6 h), pybamm-team__pybamm-4644 (2.5 h), pybamm-team__pybamm-4865 (2.0 h).

![Time per task by stage](figures/time_per_task.png)

## Tokens and cost (stage 4)

|  | Total | Median per pair | Most per pair |
|---|---|---|---|
| cost | $5.34 | $0.051 | $0.231 |
| steps | 610 | 6 | 33 |
| prompt tokens | 4,911,170 | 36,328 | 519,927 |
| cached tokens | 4,047,075 | 27,734 | 494,267 |
| completion tokens | 277,549 | 2,696 | 11,718 |
| reasoning tokens | 61,660 | 485 | 4,814 |
| seconds | 20,274 | 160 | 861 |

Cost per task (three pairs): median $0.161, most $0.495. Verdicts: {'tests': 68, 'no_difference': 22}.

## Benchmark and roles (stage 3)

Outcome classes of the tasks: {'one passes': 8, 'both pass': 12, 'none pass': 10}. Pair roles: {'pass × pass': 36, 'pass × fail': 36, 'negative control': 8, 'fail × fail': 10}. Benchmark tests failing under the gold patch, left out of the pass check: conan-io__conan-17301, conan-io__conan-17366, pydata__xarray-9586.

## Pair results (stage 5)

| Role | valid difference | flagged difference only | no difference | error | pairs |
|---|---|---|---|---|---|
| negative control | 0 | 0 | 8 | 0 | 8 |
| pass × fail | 36 | 0 | 0 | 0 | 36 |
| pass × pass | 23 | 0 | 13 | 0 | 36 |
| fail × fail | 9 | 0 | 1 | 0 | 10 |
| all | 68 | 0 | 22 | 0 | 90 |

![Pair results by role](figures/results_by_role.png)

Pairs to look at (errors, flagged-only results, controls with an unexpected result): none.

## Generated tests (stage 5)

230 tests in 68 pairs; 230 differ stably between the patches, 0 are unstable under some version. Flags among differing tests: none. Marks: {'none': 217, 'missing-API': 12, 'repr-only': 1}. Similarity to the closest developer test: median 0.41, highest 0.65; 0 count as reused.

Target coverage: 204 of 300 targets reached; in pairs with a valid difference 204 of 248.
