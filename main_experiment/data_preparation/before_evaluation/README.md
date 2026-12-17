# Before evaluation: the original data

The patches and results of the three runs, copied unchanged from [`agent_runs/`](../../../agent_runs) (repository
commit `58d9443`). Trajectories are not copied; they stay in `agent_runs/<run>/trajs/`. Rebuild this folder with
`python main_experiment/data_preparation/build_before_evaluation.py` from the repository root.

| Folder | Run | Evaluated where | Resolved (as reported) |
|---|---|---|---|
| [`gold_patch/`](gold_patch) | the dataset's reference patches | our server, full run `full_run_b0_gpt-6.1-sol` | 274/300 (26 fail) |
| [`mini-swe-agent_gpt-6.1-sol/`](mini-swe-agent_gpt-6.1-sol) | mini-SWE-agent, `openai/gpt-6.1-sol` | our server, same run | 123/300 (177 fail) |
| [`ami-agent/`](ami-agent) | ami-agent v0.7.0, Claude Opus 4.6 | leaderboard (SWE-bench-Live submission) | 189/300 |

Each run folder has `preds/preds.json` (one patch per task) and `results/results.json` (the evaluator's summary);
`README_original.md` is the run's original README where one exists.

## Other files

| File | Content |
|---|---|
| [`original_outcomes.csv`](original_outcomes.csv) | one row per task: gold passes, mini resolved, ami resolved (as reported), and ami's empty / error / incomplete / trajectory flags |
| [`ami_problems.csv`](ami_problems.csv) | every problem found in ami-agent's files, one row per task and problem |
| [`ami_eval_input/preds.json`](ami_eval_input/preds.json) | all 300 ami-agent patches, unchanged, ready for our evaluator |

## Gold patch and mini-SWE-agent

Both have clean files: 300 non-empty patches each, every task is in exactly one of `success_ids` / `failure_ids`, no
errors, no timeouts. The gold patches are byte-identical to the dataset's `patch` field for all 300 tasks. Both were
evaluated in the same run on our server (dataset revision `babb27e`); the gold patch was evaluated right after each
agent patch in the same Docker image. The 26 tasks whose gold patch fails cannot be resolved on our server by any
agent (e.g. tests that need the internet).

## ami-agent: problems in the original results

ami-agent's results come from its leaderboard submission
([SWE-bench-Live/submission](https://github.com/SWE-bench-Live/submission) at `501f80d`,
`submissions/lite/ami-agent/20260623-v0.7.0-claude-opus-4-6`), evaluated on another machine. Its per-task evaluation
logs are not in this repository, so the reason behind an error cannot be checked here.

The 300 patches match the 300 dataset tasks. The results file reports 300 submitted, 299 completed, 189 resolved,
110 unresolved, 10 empty patches and 10 errors. **19 tasks** have at least one of the problems below.

### 1. Resolved and error at the same time (6)

| Task | Gold passes on our server |
|---|---|
| conan-io__conan-17326 | yes |
| deepset-ai__haystack-8940 | yes |
| koxudaxi__datamodel-code-generator-2327 | yes |
| matplotlib__matplotlib-29537 | yes |
| pydata__xarray-9586 | yes |
| pypsa__pypsa-1091 | no |

### 2. Empty patch listed as resolved (1)

| Task | Gold passes on our server |
|---|---|
| falconry__falcon-2419 | yes |

An empty patch changes nothing, so this cannot be a real resolution.

### 3. Empty patches (10)

| Task | Gold passes on our server | Also |
|---|---|---|
| conan-io__conan-17538 | yes | |
| conan-io__conan-17967 | yes | |
| falconry__falcon-2419 | yes | listed as resolved |
| hiyouga__llama-factory-7505 | yes | incomplete, no trajectory |
| pdm-project__pdm-3419 | yes | |
| pydata__xarray-10076 | no | |
| pydata__xarray-9971 | no | |
| run-llama__llama_deploy-372 | yes | |
| run-llama__llama_deploy-458 | yes | |
| shapely__shapely-2255 | yes | error, no trajectory |

### 4. Errors (10)

The 6 tasks of section 1, plus:

| Task | Gold passes on our server | Also |
|---|---|---|
| jupyterlab__jupyter-ai-1125 | yes | no trajectory |
| reflex-dev__reflex-4371 | yes | no trajectory |
| reflex-dev__reflex-5039 | yes | no trajectory |
| shapely__shapely-2255 | yes | empty patch, no trajectory |

### 5. Incomplete (1)

`hiyouga__llama-factory-7505` (gold passes): not completed by the evaluator; its patch is empty.

### 6. No trajectory (10)

conan-io__conan-17326, deepset-ai__haystack-8940, hiyouga__llama-factory-7505, jupyterlab__jupyter-ai-1125,
koxudaxi__datamodel-code-generator-2327, pydata__xarray-9586, pypsa__pypsa-1091, reflex-dev__reflex-4371,
reflex-dev__reflex-5039, shapely__shapely-2255. All 10 are error or empty-patch tasks. This does not affect
evaluation, only trajectory analysis.

### 7. Resolved although the gold patch fails on our server (15)

Not an error in ami-agent's files, but a sign that test outcomes depend on the machine: bridgecrewio__checkov-6893,
conan-io__conan-17266, geopandas__geopandas-3471, huggingface__smolagents-285, huggingface__smolagents-405,
huggingface__smolagents-843, kedro-org__kedro-4406, kedro-org__kedro-4408, kedro-org__kedro-4427,
privacyidea__privacyidea-4226, pypsa__pypsa-1091, pypsa__pypsa-1112, python-telegram-bot__python-telegram-bot-4626,
run-llama__llama_deploy-330, run-llama__llama_deploy-356.

### Other notes

- One ami-agent patch changes only test files; about 20% of its patches edit test files (analysis 2.5, gold-passing tasks).
- ami-agent's prompt contained the names of the failing tests for almost every task and the issue's hint text for
  about two thirds of them; mini-SWE-agent got neither. Re-evaluation does not change this.

## Re-evaluating ami-agent on our server

All 300 ami-agent patches, including the 10 empty ones (so the run stays complete), are evaluated with the same
evaluator and the same local dataset copy as gold and mini-SWE-agent (`data/SWE-bench-Live`, revision
`babb27e45e072219195db7a744bbf0d3c1a36e56`, recorded in `minilab/configs/dataset_revision.txt`). From the repository
root, with `../SWE-bench-Live` set up as in [`minilab/README.md`](../../../minilab/README.md):

```bash
cat data/SWE-bench-Live/REVISION          # must print babb27e45e072219195db7a744bbf0d3c1a36e56
DATASET=data/SWE-bench-Live SPLIT=lite WORKERS=4 \
  bash minilab/scripts/evaluate.sh main_experiment/data_preparation/before_evaluation/ami_eval_input
```

`evaluate.sh` writes `ami_eval_input/eval/` (with `results.json` and per-task outputs) and `ami_eval_input/eval.log`.
Then move the outputs to [`../after_evaluation/ami-agent/`](../after_evaluation) as described there, and record the
SWE-bench-Live evaluator commit, date and number of workers.
