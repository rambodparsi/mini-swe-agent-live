# PatchDiffTest sample30_569ea3 / run_1
Run made 2026-12-24 from commit `0e67579`; model `openai/gpt-6.1-sol`. 30 tasks, 90 pairs.

## Time

| Stage | Invocations | Wall time | Jobs timed | Container time | Median job | Longest job |
|---|---|---|---|---|---|---|
| 1 · Prepare | 1 | 0.0 min | – | – | – | – |
| 2 · Static check | 1 | 0.1 min | – | – | – | – |
| 3 · Baseline runs | 5 | 14.4 h | 210 | 97.1 h | 2.8 min | 4.0 h |
| 4 · Generate | 5 | 1.3 h | 90 | 5.4 h | 2.6 min | 13.0 min |
| 5 · Validate | 4 | 38.3 min | 90 | 4.6 h | 1.5 min | 23.2 min |

Wall time is the time from start to end of each invocation of the stage, summed over invocations; container time sums the jobs, which run in parallel.

Per task, stages 3-5 together: median 45.1 min, longest conan-io__conan-17366 (26.1 h), privacyidea__privacyidea-4233 (26.0 h), conan-io__conan-17301 (25.9 h), pybamm-team__pybamm-4865 (4.1 h), pybamm-team__pybamm-4644 (4.1 h).

![Time per task by stage](figures/time_per_task.png)

## Tokens and cost (stage 4)

|  | Total | Median per pair | Most per pair |
|---|---|---|---|
| cost | $5.24 | $0.053 | $0.189 |
| steps | 578 | 6 | 24 |
| prompt tokens | 4,631,829 | 35,238 | 319,385 |
| cached tokens | 3,774,766 | 26,706 | 292,198 |
| completion tokens | 272,166 | 2,909 | 9,228 |
| reasoning tokens | 58,850 | 531 | 3,121 |
| seconds | 19,554 | 171 | 782 |

Cost per task (three pairs): median $0.169, most $0.470. Verdicts: {'tests': 65, 'no_difference': 22}.

## Benchmark and roles (stage 3)

Outcome classes of the tasks: {'one passes': 7, 'both pass': 12, 'none pass': 10}. Pair roles: {'pass × pass': 36, 'pass × fail': 34, 'negative control': 7, 'fail × fail': 10}. Benchmark tests failing under the gold patch, left out of the pass check: conan-io__conan-17301, conan-io__conan-17366.

## Pair results (stage 5)

| Role | valid difference | flagged difference only | no difference | error | pairs |
|---|---|---|---|---|---|
| negative control | 0 | 0 | 7 | 0 | 7 |
| pass × fail | 34 | 0 | 0 | 0 | 34 |
| pass × pass | 21 | 0 | 15 | 0 | 36 |
| fail × fail | 9 | 0 | 1 | 0 | 10 |
| all | 64 | 0 | 23 | 0 | 87 |

![Pair results by role](figures/results_by_role.png)

Pairs to look at (errors, flagged-only results, controls with an unexpected result): none.

## Generated tests (stage 5)

246 tests in 65 pairs; 245 differ stably between the patches, 0 are unstable under some version. Flags among differing tests: none. Marks: {'none': 230, 'missing-API': 13, 'warning/log-only': 2}. Similarity to the closest developer test: median 0.40, highest 0.71; 0 count as reused.

Target coverage: 208 of 296 targets reached; in pairs with a valid difference 204 of 238.

Error logs: `errors_stage3.txt`, `errors_stage4.txt`.
