# PatchDiffTest sample30_569ea3 / run_1
Run made 2026-12-24 from commit `0e67579`; model `openai/gpt-6.1-sol`. 30 tasks, 90 pairs.

## Time

| Stage | Invocations | Wall time | Jobs timed | Container time | Median job | Longest job |
|---|---|---|---|---|---|---|
| 1 · Prepare | 1 | 0.0 min | – | – | – | – |
| 2 · Static check | 1 | 0.1 min | – | – | – | – |
| 3 · Baseline runs | 6 | 21.3 h | 210 | 86.7 h | 2.8 min | 3.8 h |
| 4 · Generate | 6 | 1.4 h | 90 | 5.6 h | 2.9 min | 13.0 min |
| 5 · Validate | 5 | 55.6 min | 90 | 4.4 h | 1.5 min | 17.3 min |

Wall time is the time from start to end of each invocation of the stage, summed over invocations; container time sums the jobs, which run in parallel.

Per task, stages 3-5 together: median 45.1 min, longest conan-io__conan-17366 (26.1 h), conan-io__conan-17301 (25.9 h), privacyidea__privacyidea-4233 (15.6 h), pybamm-team__pybamm-4865 (4.1 h), pybamm-team__pybamm-4644 (4.1 h).

![Time per task by stage](figures/time_per_task.png)

## Tokens and cost (stage 4)

|  | Total | Median per pair | Most per pair |
|---|---|---|---|
| cost | $5.36 | $0.053 | $0.189 |
| steps | 592 | 6 | 24 |
| prompt tokens | 4,729,433 | 34,956 | 319,385 |
| cached tokens | 3,847,434 | 26,623 | 292,198 |
| completion tokens | 277,303 | 2,825 | 9,228 |
| reasoning tokens | 59,580 | 526 | 3,121 |
| seconds | 20,169 | 172 | 782 |

Cost per task (three pairs): median $0.168, most $0.470. Verdicts: {'tests': 67, 'no_difference': 23}.

## Benchmark and roles (stage 3)

Outcome classes of the tasks: {'one passes': 8, 'both pass': 12, 'none pass': 10}. Pair roles: {'pass × pass': 36, 'pass × fail': 36, 'negative control': 8, 'fail × fail': 10}. Benchmark tests failing under the gold patch, left out of the pass check: conan-io__conan-17301, conan-io__conan-17366.

## Pair results (stage 5)

| Role | valid difference | flagged difference only | no difference | error | pairs |
|---|---|---|---|---|---|
| negative control | 0 | 0 | 8 | 0 | 8 |
| pass × fail | 36 | 0 | 0 | 0 | 36 |
| pass × pass | 21 | 0 | 15 | 0 | 36 |
| fail × fail | 9 | 0 | 1 | 0 | 10 |
| all | 66 | 0 | 24 | 0 | 90 |

![Pair results by role](figures/results_by_role.png)

Pairs to look at (errors, flagged-only results, controls with an unexpected result): none.

## Generated tests (stage 5)

248 tests in 67 pairs; 247 differ stably between the patches, 0 are unstable under some version. Flags among differing tests: none. Marks: {'none': 232, 'missing-API': 13, 'warning/log-only': 2}. Similarity to the closest developer test: median 0.40, highest 0.71; 0 count as reused.

Target coverage: 208 of 299 targets reached; in pairs with a valid difference 204 of 240.

Error logs: `errors_stage3.txt`, `errors_stage4.txt`.
