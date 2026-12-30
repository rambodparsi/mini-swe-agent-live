# PatchDiffTest sample30_569ea3 / run_2
Run made 2026-12-28 from commit `85393439`; model `openai/gpt-6.1-sol`. 30 tasks, 90 pairs.

## Time

| Stage | Invocations | Wall time | Jobs timed | Container time | Median job | Longest job |
|---|---|---|---|---|---|---|
| 1 · Prepare | 1 | 0.0 min | – | – | – | – |
| 2 · Static check | 1 | 0.1 min | – | – | – | – |
| 3 · Baseline runs | 2 | 18.9 h | 210 | 75.3 h | 2.5 min | 3.7 h |
| 4 · Generate | 2 | 57.1 min | 90 | 5.3 h | 2.8 min | 32.9 min |
| 5 · Validate | 2 | 53.2 min | 90 | 4.5 h | 1.3 min | 15.3 min |

Wall time is the time from start to end of each invocation of the stage, summed over invocations; container time sums the jobs, which run in parallel.

Per task, stages 3-5 together: median 37.1 min, longest conan-io__conan-17366 (20.9 h), conan-io__conan-17301 (20.4 h), privacyidea__privacyidea-4233 (15.8 h), pybamm-team__pybamm-4644 (4.6 h), pybamm-team__pybamm-4865 (4.0 h).

![Time per task by stage](figures/time_per_task.png)

## Tokens and cost (stage 4)

|  | Total | Median per pair | Most per pair |
|---|---|---|---|
| cost | $5.38 | $0.054 | $0.302 |
| steps | 600 | 6 | 32 |
| prompt tokens | 5,190,610 | 34,868 | 720,535 |
| cached tokens | 4,323,443 | 27,595 | 682,709 |
| completion tokens | 278,587 | 2,828 | 13,962 |
| reasoning tokens | 63,835 | 472 | 5,844 |
| seconds | 19,067 | 166 | 1,972 |

Cost per task (three pairs): median $0.158, most $0.574. Verdicts: {'tests': 69, 'no_difference': 21}.

## Benchmark and roles (stage 3)

Outcome classes of the tasks: {'one passes': 8, 'both pass': 11, 'none pass': 11}. Pair roles: {'pass × pass': 33, 'pass × fail': 38, 'negative control': 8, 'fail × fail': 11}. Benchmark tests failing under the gold patch, left out of the pass check: conan-io__conan-17366.

## Pair results (stage 5)

| Role | valid difference | flagged difference only | no difference | error | pairs |
|---|---|---|---|---|---|
| negative control | 0 | 0 | 8 | 0 | 8 |
| pass × fail | 38 | 0 | 0 | 0 | 38 |
| pass × pass | 21 | 0 | 12 | 0 | 33 |
| fail × fail | 10 | 0 | 1 | 0 | 11 |
| all | 69 | 0 | 21 | 0 | 90 |

![Pair results by role](figures/results_by_role.png)

Pairs to look at (errors, flagged-only results, controls with an unexpected result): none.

## Generated tests (stage 5)

246 tests in 69 pairs; 246 differ stably between the patches, 0 are unstable under some version. Flags among differing tests: none. Marks: {'none': 234, 'missing-API': 10, 'repr-only': 2}. Similarity to the closest developer test: median 0.40, highest 0.61; 0 count as reused.

Target coverage: 208 of 299 targets reached; in pairs with a valid difference 208 of 251.

Error logs: `errors_stage3.txt`, `errors_stage4.txt`.
