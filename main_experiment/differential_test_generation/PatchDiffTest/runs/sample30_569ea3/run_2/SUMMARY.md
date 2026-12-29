# PatchDiffTest sample30_569ea3 / run_2
Run made 2026-12-28 from commit `85393439`; model `openai/gpt-6.1-sol`. 30 tasks, 90 pairs.

## Time

| Stage | Invocations | Wall time | Jobs timed | Container time | Median job | Longest job |
|---|---|---|---|---|---|---|
| 1 · Prepare | 1 | 0.0 min | – | – | – | – |
| 2 · Static check | 1 | 0.1 min | – | – | – | – |
| 3 · Baseline runs | 1 | 13.6 h | 210 | 93.6 h | 2.5 min | 4.1 h |
| 4 · Generate | 1 | 49.2 min | 90 | 5.1 h | 2.7 min | 32.9 min |
| 5 · Validate | 1 | 37.8 min | 87 | 4.0 h | 1.3 min | 14.8 min |

Wall time is the time from start to end of each invocation of the stage, summed over invocations; container time sums the jobs, which run in parallel.

Per task, stages 3-5 together: median 37.1 min, longest privacyidea__privacyidea-4233 (25.7 h), conan-io__conan-17366 (20.9 h), conan-io__conan-17301 (20.4 h), keras-team__keras-21072 (10.3 h), pybamm-team__pybamm-4644 (4.6 h).

![Time per task by stage](figures/time_per_task.png)

## Tokens and cost (stage 4)

|  | Total | Median per pair | Most per pair |
|---|---|---|---|
| cost | $5.24 | $0.054 | $0.302 |
| steps | 582 | 6 | 32 |
| prompt tokens | 5,058,811 | 33,718 | 720,535 |
| cached tokens | 4,216,498 | 27,216 | 682,709 |
| completion tokens | 271,818 | 2,882 | 13,962 |
| reasoning tokens | 62,178 | 475 | 5,844 |
| seconds | 18,398 | 166 | 1,972 |

Cost per task (three pairs): median $0.165, most $0.574. Verdicts: {'tests': 67, 'no_difference': 20}.

## Benchmark and roles (stage 3)

Outcome classes of the tasks: {'one passes': 7, 'both pass': 11, 'none pass': 11}. Pair roles: {'pass × pass': 33, 'pass × fail': 36, 'negative control': 7, 'fail × fail': 11}. Benchmark tests failing under the gold patch, left out of the pass check: conan-io__conan-17366.

## Pair results (stage 5)

| Role | valid difference | flagged difference only | no difference | error | pairs |
|---|---|---|---|---|---|
| negative control | 0 | 0 | 7 | 0 | 7 |
| pass × fail | 36 | 0 | 0 | 0 | 36 |
| pass × pass | 21 | 0 | 12 | 0 | 33 |
| fail × fail | 10 | 0 | 1 | 0 | 11 |
| all | 67 | 0 | 20 | 0 | 87 |

![Pair results by role](figures/results_by_role.png)

Pairs to look at (errors, flagged-only results, controls with an unexpected result): none.

## Generated tests (stage 5)

250 tests in 67 pairs; 250 differ stably between the patches, 0 are unstable under some version. Flags among differing tests: none. Marks: {'none': 237, 'missing-API': 11, 'repr-only': 2}. Similarity to the closest developer test: median 0.40, highest 0.61; 0 count as reused.

Target coverage: 207 of 296 targets reached; in pairs with a valid difference 207 of 249.

Error logs: `errors_stage3.txt`, `errors_stage4.txt`.
