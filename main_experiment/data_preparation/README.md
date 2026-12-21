# Data preparation

First step of the main experiment: the patches of two agents and the gold patch on the 300 tasks of
SWE-bench-Live **lite** (dataset revision `babb27e`), and one evaluation of all three on our server.

## The three runs

| Run | What it is | Evaluated where | Resolved |
|---|---|---|---|
| gold patch | the dataset's reference fix, no agent | our server | 274/300 |
| mini-SWE-agent | this repository's agent, `openai/gpt-6.1-sol`, one attempt per task, no network in the container | our server | 123/300 (122/274 where gold passes) |
| ami-agent | ami-agent v0.7.0, Claude Opus 4.6, leaderboard submission | the submitter's machine; re-evaluated on our server | 189/300 as reported; **145/300 on our server** (final, see `after_evaluation/`) |

Gold and mini-SWE-agent were evaluated in the same run on our server, and their files are clean. The gold patch fails
on our server for 26 tasks (e.g. tests that need the internet); no agent can resolve those there.

ami-agent's results were not produced on our server, and its results file has problems in **19 tasks**:

| Problem | Tasks |
|---|---|
| listed as both resolved and error | 6: conan-17326, haystack-8940, datamodel-code-generator-2327, matplotlib-29537, xarray-9586, pypsa-1091 |
| empty patch listed as resolved | 1: falcon-2419 |
| empty patch | 10: conan-17538, conan-17967, falcon-2419, llama-factory-7505, pdm-3419, xarray-10076, xarray-9971, llama_deploy-372, llama_deploy-458, shapely-2255 |
| error (beyond the 6 above) | 4: jupyter-ai-1125, reflex-4371, reflex-5039, shapely-2255 |
| incomplete | 1: llama-factory-7505 |
| no trajectory | 10 (all error or empty-patch tasks) |

It also resolves 15 tasks whose gold patch fails on our server. Full task IDs and details:
[`before_evaluation/README.md`](before_evaluation/README.md) and
[`before_evaluation/ami_problems.csv`](before_evaluation/ami_problems.csv).

To compare the agents under one evaluation, **all 300 ami-agent patches were re-evaluated on our server** with the
same evaluator. This removes the evaluation differences, but not the prompt difference: ami-agent's prompt contained
the failing-test names for almost every task and hints for about two thirds of them.

## Before and after evaluation

| Run | Before evaluation (`before_evaluation/`) | After evaluation (`after_evaluation/`) | Change |
|---|---|---|---|
| gold patch | 274/300, our server | **274/300**, our server, unchanged | none |
| mini-SWE-agent | 123/300 (122/274), our server | **123/300** (122/274), our server, unchanged | none |
| ami-agent | 189/300 (174/274), leaderboard | **145/300** (145/274), our server, normalized patches | −44 |

The numbers in brackets count only the 274 tasks whose gold patch passes on our server.

Gold and mini-SWE-agent were not run again. Their results come from our server already, and the swe-patch-evaluator's
normalization changes none of their patches.

ami-agent went through three steps on our server:

| Step | Resolved | What changed |
|---|---|---|
| leaderboard (before evaluation) | 189/300 | submitter's machine; results file with problems in 19 tasks |
| 1. first server run, official evaluator | 132/300 | 38 corrupt patches never applied; 55 patches changed the benchmark's test files. One task has both problems. |
| 2. problem tasks, swe-patch-evaluator | 49/92 changed tasks resolved (36 in step 1) | stripped blank lines restored; test-file changes that clash with `test_patch` dropped |
| 3. final (step 2 for the 92 changed tasks, step 1 for the other 208) | **145/300** | +19 repaired patches, +2 with test files dropped, −8 that only passed ami-agent's own versions of the tests |

Most of the gap to the leaderboard comes from three groups:
- 15 tasks whose gold patch also fails on our server (environment);
- the 8 tasks where ami-agent had overwritten the benchmark's FAIL_TO_PASS tests with its own;
- tasks that fail the benchmark's tests on our server with the patch applied.

Details: [`after_evaluation/README.md`](after_evaluation/README.md).

## Folders

| Folder | Content |
|---|---|
| [`before_evaluation/`](before_evaluation/README.md) | the original patches and results of the three runs, the ami-agent problem list, and the input and command for evaluating ami-agent on our server |
| [`after_evaluation/`](after_evaluation/README.md) | gold and mini-SWE-agent unchanged; ami-agent in three steps: first server run, problem tasks with the swe-patch-evaluator, final results |

| File | Content |
|---|---|
| [`patches_before_evaluation.csv`](patches_before_evaluation.csv) | one row per task: gold, mini-SWE-agent and ami-agent patch and whether it resolved the task; ami-agent's published patch and leaderboard result |
| [`patches_after_evaluation.csv`](patches_after_evaluation.csv) | the same, with ami-agent's normalized patch (as evaluated on our server) and its final result |

Columns: `instance_id, gold_patch, gold_resolved, mini_patch, mini_resolved, ami_patch, ami_resolved`. Gold and
mini-SWE-agent are identical in both files.

`build_patch_tables.py` builds the two CSV files; `build_before_evaluation.py` rebuilds `before_evaluation/` from `agent_runs/`; `analyse_first_server_run.py` builds
the cause table of the first server run; `build_final_ami_results.py` builds the final ami-agent results (all from the
repository root).
