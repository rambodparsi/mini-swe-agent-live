# After evaluation: all three runs evaluated on our server

Gold patch and mini-SWE-agent were evaluated on our server before this experiment, and their results are final.
ami-agent's results came from the leaderboard, so we evaluated all its patches on our server. That first evaluation
uncovered problems in the published patch file. We fixed them with the
[`swe-patch-evaluator`](../../../swe-patch-evaluator/README.md) and evaluated the affected tasks again. This folder
holds every step and the final result.

| Folder | Content |
|---|---|
| [`gold_patch/`](gold_patch) | patches and results, same as in `before_evaluation/` (274/300 resolved) |
| [`mini-swe-agent_gpt-6.1-sol/`](mini-swe-agent_gpt-6.1-sol) | patches and results, same as in `before_evaluation/` (123/300 resolved) |
| [`ami-agent/preds/`](ami-agent/preds) | ami-agent's 300 published patches, unchanged |
| [`ami-agent/1_first_server_run/`](ami-agent/1_first_server_run) | step 1: all 300 patches with the official SWE-bench-Live evaluator |
| [`ami-agent/2_swe_patch_evaluator/`](ami-agent/2_swe_patch_evaluator/README.md) | step 2: the problem tasks with normalized patches |
| [`ami-agent/3_final/`](ami-agent/3_final/README.md) | step 3: final ami-agent results (steps 1 and 2 combined) |

## Step 1: first evaluation of ami-agent on our server

**Setup.** All 300 ami-agent patches (`before_evaluation/ami_eval_input/preds.json`), evaluated with
`minilab/scripts/evaluate.sh`. That script runs the SWE-bench-Live evaluator (commit `afac77f`) on dataset revision
`babb27e` with 4 workers, the same setup as gold and mini-SWE-agent. The run finished on 2026-12-18.

**Files** in [`ami-agent/1_first_server_run/`](ami-agent/1_first_server_run):

| File | Content |
|---|---|
| `results.json` | the evaluator's summary (official format) |
| `eval.log` | the evaluator's console output, including every `git apply` failure |
| `per_task_reports.tar.gz` | `eval/<task>/report.json` and `status.json` of the 290 evaluated tasks (the raw test logs, 491 MB, stay on the server) |
| `log_tails.tar.gz` | the last 200 lines of each task's test log |
| `outcomes.csv` | per task: gold passes, leaderboard vs server result, cause of failure, normalization that applies |

`outcomes.csv` is built by [`../analyse_first_server_run.py`](../analyse_first_server_run.py) from the evaluator's
output folder.

**Result: 132/300 resolved on our server, against 189/300 on the leaderboard.** No errors, no incomplete tasks, and 10
empty patches. The two results agree on 237 tasks. 60 tasks were resolved on the leaderboard but not here, and 3 were
resolved here but not on the leaderboard (qtile-5154, llama_deploy-397, tox-3388). On the 274 tasks whose gold patch
passes on our server, the counts are 132 (server) against 174 (leaderboard).

### Why 60 tasks were lost

| Cause | Lost | gold passes | gold fails |
|---|---|---|---|
| patch corrupt: `git apply` cannot parse it | 25 | 21 | 4 |
| patch edits files that `test_patch` also changes | 13 | 11 | 2 |
| only PASS_TO_PASS tests fail | 13 | 5 | 8 |
| FAIL_TO_PASS tests fail | 8 | 7 | 1 |
| empty patch (falcon-2419; listed as resolved on the leaderboard) | 1 | 1 | 0 |

The first two causes come from the patch file, not from ami-agent's code:

**1. Corrupt patches (38 tasks; 25 of them resolved on the leaderboard).** In 38 published patches, the last hunk is
missing its trailing blank context lines: 1 line in 31 patches and 2 lines in 7. For example, pvlib-2249's last hunk
declares 8 old lines (`@@ -413,8 +413,10 @@`) but holds 6. The two blank lines before the next `def` are gone, which is
what stripping whitespace from the whole patch text does. `git apply` rejects such a patch as corrupt, and the
evaluator then tests the unchanged code, so the task fails. The evaluator only prints a warning; `report.json`
records nothing about it. In all 38 patches, the damaged hunk is the last hunk of the patch, and the missing lines are
blank in the real file at the base commit. Restored, all 38 patches apply to the real files. ami-agent's pvlib-2249 fix
has the same logic as the gold patch, which passes; it failed here only because it was never applied.

**2. Patches that edit the benchmark's test files (55 tasks; 19 failed here, 14 of them resolved on the
leaderboard).** ami-agent's prompt contained the names of the failing tests, and in 55 tasks its patch also edits the
test files that the task's `test_patch` changes. The evaluator applies `test_patch` first, then the agent's patch
with `git apply --reject`, which applies the hunks that fit and drops the rest. The agent's test edits then land on
top of the benchmark's tests and can break them. 36 of the 55 tasks were resolved anyway; of the 19 that failed, one
(trimesh-2363) is also a corrupt patch.

**The other causes.**
- Of the 13 tasks lost because only PASS_TO_PASS tests fail, 8 are tasks whose gold patch also fails on our server.
  These tests depend on the machine (for example kedro-4406/4408/4427: 25 tests each; python-telegram-bot-4626: 465
  tests).
- The other 5 fail on one test each. The conan tasks 17292, 17301 and 17302 all fail on `test_token_expired`, and
  briefcase-2214 fails on a download test, so they may be flaky.
- In two tasks (cfn-lint-3862, ipython-14838), the published patch imports a module it never adds. The leaderboard
  resolved both, so it probably evaluated a different version of the patches than the published one.

## Step 2: the problem tasks with the swe-patch-evaluator

The [`swe-patch-evaluator`](../../../swe-patch-evaluator/README.md) repeats the official evaluation step for step. It
also records whether each patch applied, and it can normalize patches first. Two rules are used here, and neither
changes a `+` or `-` line:

- **Repair stripped context:** restore the blank context lines missing at the end of a hunk. `git apply` checks the
  restored lines against the real file.
- **Drop test-file changes (`overlapping`):** remove the patch's changes to files that `test_patch` also changes. This
  is what the original SWE-bench harness does by resetting those files before applying `test_patch`.

The rules change **92 ami-agent patches**: 37 repaired, 54 with test files dropped, 1 both. They change no gold or
mini-SWE-agent patch. One patch (weasyprint-2387) only edited test files, so it becomes empty.

**Runs:**

| Run | Tasks | Purpose |
|---|---|---|
| `ami_pilot` | 10 (3 repaired, 3 with test files dropped, 4 controls) | check the evaluator on the server |
| `ami_problem_tasks` | 112 = the 92 changed tasks + 20 unchanged controls | the result used in step 3 |

The 20 controls have unchanged patches (10 resolved and 10 failed in step 1). They must give the same results as in
step 1. That shows the swe-patch-evaluator evaluates like the official evaluator, so any change in the 92 tasks comes
from the normalization.

Checked before running: the evaluator's parser and grading reproduce step 1's `status.json`, `report.json` and
`results.json` for all 290 evaluated tasks.

**Pilot (2026-12-19, 10 tasks, 8 workers, 49 min): the evaluator works as intended.**
[Run folder](ami-agent/2_swe_patch_evaluator/ami_pilot/20261219-184556/summary.md).

| Task | Rule | Step 1 | Pilot | FAIL_TO_PASS step 1 → pilot |
|---|---|---|---|---|
| pvlib-2249 | repair | failed | **resolved** | 0/7 → 7/7 |
| mesa-2394 | repair | failed | **resolved** | 0/1 → 1/1 |
| haystack-8489 | repair | failed | failed | 0/4 → 1/4 (patch now applies; failed on the leaderboard too) |
| haystack-8799 | drop tests | resolved | resolved | 6/6 → 6/6 |
| dynaconf-1225 | drop tests | resolved | resolved | 5/5 → 5/5 |
| starlette-2812 | drop tests | failed (2 PASS_TO_PASS) | failed (same 2) | 2/2 → 2/2 |
| briefcase-2088, checkov-7002 | control | resolved | resolved | same |
| cfn-lint-3866, conan-17366 | control | failed | failed | same |

- **Controls:** all 4 give the same result and the same test counts as step 1.
- **Repaired patches:** all 3 now apply (`pred_apply: ok`), and the 2 that the leaderboard resolved are resolved here
  too.
- **Dropped test files:** the 3 patches whose test-file changes were dropped give the same result as in step 1.
- **Run time:** conan-17366 alone took 48 minutes of the 49.

**Problem tasks (2026-12-19, 112 tasks, 8 workers, 4 h 23 min):**
[run folder](ami-agent/2_swe_patch_evaluator/ami_problem_tasks/20261219-194651/summary.md). 52/112 resolved (46 in
step 1); 10 pilot tasks were reused from the cache.

| Group | Tasks | Resolved in step 1 | Resolved now | Resolved on the leaderboard |
|---|---|---|---|---|
| repaired (incl. trimesh-2363, also test files dropped) | 38 | 0 | **16** | 25 |
| test files dropped | 54 | 36 | **26** (+ 4 timeouts, see the conan rerun) | 48 |
| controls (unchanged) | 20 | 10 | 10, all identical to step 1 | 10 |

- **Controls:** all 20 give the same result as step 1.
- **Repaired patches:** all 38 now apply. 16 are resolved; the other 22 fail on the benchmark's tests with the patch
  applied, as they would have on the leaderboard's machine (9 of them were resolved there).
- **Dropped test files reveal tests that ami-agent overwrote.** In 47 of the 55 patches that change the benchmark's
  test files, ami-agent adds tests with exactly the names of the task's FAIL_TO_PASS tests. Its prompt contained those
  names. With `git apply --reject`, ami-agent's versions land on top of the benchmark's tests, so the evaluator partly
  graded ami-agent's own tests. With the test-file changes dropped, the benchmark's own tests run.
  - Of the 35 such tasks resolved in step 1, 24 still pass the benchmark's tests.
  - **8 now fail:** dynaconf-1249, flexget-4244, fonttools-3682, ipython-14798, pvlib-2286, pvlib-2291, pybamm-4865,
    sphinx-13127. The failures are real: for example, the benchmark's test raises `ImportError` on dynaconf-1249 and
    `TypeError` on pvlib-2286, because ami-agent's fix has a different interface from the one the tests expect.
    sphinx-13127 also has one rejected hunk in a non-Python template, which does not affect the failing tests.
  - The other 3 are among the conan timeouts below.
  - conan-18037 was not resolved in step 1 and is resolved now.
- **8 conan tasks timed out** (17092, 17102, 17123, 17382, 17408, 17517, 17520, 17917). conan's `test_cmds` run the
  whole suite twice, the task list was sorted, so all conan tasks ran at the same time, and after 150 min the first
  pass was about 55% done. pytest prints results only at the end, so these tasks have no result yet.
  - Step 1 (4 workers) finished them.
  - The evaluator now reports `timeout` as its own reason and starts tasks round-robin over repositories.
  - They are rerun with `configs/ami_conan_timeouts.yaml` (4 workers, 300 min). A longer limit only lets slow runs
    finish; it does not change how a finished run is graded.

**Conan rerun (2026-12-20, 8 tasks, 4 workers, 300-min limit, 5 h 25 min):**
[run folder](ami-agent/2_swe_patch_evaluator/ami_conan_timeouts/20261220-020210/summary.md).
- All 8 tasks finished; 7 are resolved (17102, 17123, 17382, 17408, 17517, 17520, 17917) and 17092 fails a
  FAIL_TO_PASS test.
- 4 of the resolved tasks were not resolved in step 1: 17123, 17382 and 17517 are repaired patches, and 17102 had
  its test files dropped.
- The 3 tasks resolved in step 1 (17408, 17520, 17917) are still resolved, with the benchmark's own tests.
- Each task took 113–198 min. 17408 and 17520 needed more than 150 min with 4 conan tasks at once; in step 1 they
  finished within 150 min next to lighter tasks.

## Step 3: final ami-agent results

**Rule:** the 92 tasks whose patch normalization changes take their result from step 2. The other 208 tasks keep their
result from step 1, since their patch is the same and the evaluation is the same (the controls check this).
[`../build_final_ami_results.py`](../build_final_ami_results.py) builds `3_final/results.json` (official format),
`outcomes.csv` and `summary.json` from the step 2 run folder.

**Final result: 145/300 resolved** ([`3_final/results.json`](ami-agent/3_final/results.json), built from the
`ami_problem_tasks` run and the conan rerun). Every resolved task is one where the gold patch passes on our server.

| | Leaderboard | Step 1 (our server) | Final (our server, normalized) |
|---|---|---|---|
| resolved / 300 | 189 | 132 | **145** |
| resolved / 274 (gold passes) | 174 | 132 | **145** |

| Group | Tasks | Leaderboard | Step 1 | Final |
|---|---|---|---|---|
| repaired | 38 | 25 | 0 | 19 |
| test files dropped (not repaired) | 54 | 48 | 36 | 30 |
| unchanged | 208 | 116 | 96 | 96 |

**From step 1 to final:**
- +21 tasks: 19 repaired patches that now apply, plus conan-18037 and conan-17102, which had their test files
  dropped.
- −8 tasks: those whose resolution came from ami-agent's own versions of the FAIL_TO_PASS tests.

**Final against the leaderboard:**
- 141 tasks are resolved in both.
- 4 are resolved only here.
- 48 are resolved only on the leaderboard:
  - 15 are tasks whose gold patch fails on our server (environment);
  - 8 are the tests ami-agent overwrote;
  - falcon-2419 has an empty patch;
  - the rest fail on the benchmark's tests on our server.

The ami-agent prompt contained the failing-test names for almost every task and the issue's hints for about two
thirds of them; mini-SWE-agent got neither. Re-evaluation does not change that difference.
