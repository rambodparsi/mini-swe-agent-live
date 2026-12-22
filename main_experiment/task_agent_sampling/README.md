# Task and agent analysis, and the sample for differential test generation

This part takes the 300 SWE-bench-Live lite tasks, the gold patch and two agents' patches (mini-SWE-agent with
`openai/gpt-6.1-sol`, ami-agent v0.7.0 with Claude Opus 4.6), all evaluated on our server, and ends with **30 tasks
(90 patch pairs) for differential test generation**. Every step is a script that makes its own tables and plots; each
folder's README explains the results.

## Sampling overview

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 420}}}%%
flowchart TD
    A["<b>Start: 300 tasks</b><br/>All tasks of SWE-bench-Live lite."] -->|"The gold patch fails on our server for 26 tasks; they leave."| B

    subgraph P1["Parts 1–2: the tasks and the agents"]
        B["<b>274 gold-passing tasks</b><br/>These tasks come from 66 repositories.<br/>ami-agent passes 145 of them and mini-SWE-agent 122."]
    end

    B --> C

    subgraph P3["Part 3: are the patches identical?"]
        C["<b>822 patch pairs</b><br/>Each task gives three pairs: gold × mini, gold × ami and mini × ami.<br/>Each pair is compared as text and gets one class:<br/>exact, Type-1, same change in another place, Type-2, different or empty patch.<br/>72 pairs are identical (exact or Type-1) and cannot behave differently."]
    end

    C --> D

    subgraph P4["Part 4: outcome classes and filters"]
        D["<b>Three outcome classes</b><br/>Both agents pass: 92 tasks.<br/>Exactly one agent passes: 83 tasks.<br/>No agent passes: 99 tasks."]
        D --> F["<b>Four filters remove 20 tasks</b><br/>All three patches are identical, so nothing can differ: 6 tasks.<br/>ami-agent's patch is empty: 9 tasks.<br/>ami-agent failed for an environment reason, not a wrong fix: 2 tasks.<br/>The gold patch changes no Python file: 3 tasks."]
        F --> G["<b>254 tasks are left to sample from</b><br/>Both pass: 84 tasks.<br/>One passes: 78 tasks (26 where only mini passes, 52 where only ami passes).<br/>None pass: 92 tasks."]
    end

    G --> H

    subgraph P5["Part 5: stratified, balanced sampling with seed 0"]
        H["<b>Step 1: strata</b><br/>Each outcome class gets 10 tasks.<br/>In 'one passes', 5 tasks come from mini's wins and 5 from ami's wins."]
        H --> I["<b>Step 2: four cells inside each class</b><br/>Fix scope: the gold patch changes one function or several.<br/>Benchmark test strength: the task has one FAIL_TO_PASS test or several.<br/>Every class gets the same mix: 5 + 5 on each criterion."]
        I --> J["<b>Step 3: random draw inside each cell</b><br/>Tasks are taken in a random order given by the seed.<br/>A task is skipped if its repository is already in the same class.<br/>The draw runs once; nothing is redrawn."]
    end

    J --> K["<b>Result: 30 tasks and 90 patch pairs</b><br/>8 pairs are identical and serve as negative controls.<br/>6 pairs are Type-2 near misses and 76 pairs are different.<br/>The tasks come from 24 repositories."]
    K --> L["<b>Next: differential test generation</b><br/>Tests are generated for the pairs of the 30 tasks."]
```

*How to read:* read from top to bottom. Each box is one step and says how many tasks or pairs it has; the text on an
arrow says what leaves at that step. Each yellow group is one folder of this part (see the table below).

## Folders

| Folder | What it does | Main files |
|---|---|---|
| [`1_tasks`](1_tasks/README.md) | Describes the tasks before any agent: repositories, months, issue features, gold fix size, tests | `analyse_tasks.py`, `tables/tasks.csv` (one row per task), F1–F7 |
| [`2_agents`](2_agents/README.md) | Compares the two agents on the 274 gold-passing tasks: pass rates, outcome categories, patch profiles, similarity to gold | `analyse_agents.py`, `tables/tasks_agents.csv` (tasks + agent results), F1–F8 |
| [`3_patches`](3_patches/README.md) | Static comparison of every pair of patches (gold × mini, gold × ami, mini × ami): which are identical, near misses or different, grounded in the clone literature | `analyse_patches.py`, `tables/pairs.csv`, [`examples.md`](3_patches/examples.md) (each class with real examples), F1–F2 |
| [`4_samples/sample_pool`](4_samples/sample_pool/README.md) | One CSV per patch class, and all tasks with the class of each pair | `build_sample_pool.py`, `all_tasks_by_classes.csv`, two plots |
| [`4_samples/sample_selection_process`](4_samples/sample_selection_process/README.md) | Puts the tasks into three outcome classes, describes each class, and applies the filters before sampling | `build_outcome_classes.py`, `filter_tasks.py`, `all_tasks_by_outcome.csv`, `filtered_tasks.csv`, F1–F6 |
| [`5_sampling`](5_sampling/README.md) | Draws the 30 tasks: stratified by outcome class, balanced on fix scope and benchmark test strength | `sample_tasks.py`, `sample.csv`, `sample_instances.txt`, F1–F2 |

To rebuild everything, run the scripts in folder order from the repository root (part 4: `build_sample_pool.py`,
then `build_outcome_classes.py`, then `filter_tasks.py`).

## What was done, step by step

1. **Tasks (part 1).** Of the 300 tasks, the gold patch passes on our server for **274**; these are the analysis
   set, and nothing else is excluded. They come from 66 repositories, and conan and cfn-lint alone hold 20% of them.
   The median gold fix changes 20 lines in one file.
2. **Agents (part 2).** On the 274 tasks, ami-agent passes **145 (52.9%)** and mini-SWE-agent **122 (44.5%)**; the
   difference is significant (McNemar p = 0.015). Each task gets an outcome category: both pass 92, only mini 30,
   only ami 53, both fail 99. The categories differ most in the size of the fix: the harder the task, the larger the
   gold fix. This fix size is the main confound of any comparison between categories.
3. **Patch identity (part 3).** Every pair of patches is compared statically, after removing comments and layout,
   with classes from the clone literature: exact, Type-1 (same code apart from whitespace, layout and comments), same
   change in another place, Type-2 (only names or literals differ), and different. ami-agent wrote gold's patch in 39
   tasks and mini-SWE-agent in 11; mini and ami wrote the same patch in 22. All 72 identical pairs have the same test
   outcome, which checks the method from outside. Identical pairs need no differential test generation.
4. **Classes and filters (part 4).** The tasks are grouped by outcome into three classes: **both pass, one passes,
   none pass**. Four filters remove 20 tasks: all three patches identical (6), ami's patch empty (9), ami's evaluation
   failed for an environment reason (2), and the gold fix changes no Python file (3). **254 tasks** are left: 84 both
   pass, 78 one passes (26 mini, 52 ami), 92 none pass.
5. **Sampling (part 5).** 10 tasks are drawn per class; in "one passes", 5 where only mini passes and 5 where only ami
   passes. Inside every class the same mix is drawn on two task criteria, both measured and not labelled by an LLM:
   - **fix scope:** the gold patch changes one function or several;
   - **benchmark test strength:** the task has one FAIL_TO_PASS test or several.

   Each class gets 5 + 5 on each criterion, so differences between classes in the test-generation results cannot come
   from these two criteria. The draw is random inside each cell (seed 0), with at most one task per repository per
   class and no redraws.

## The 30 tasks

| Class | Cell | Task | Gold lines changed | FAIL_TO_PASS tests | Identical patches |
|---|---|---|---|---|---|
| both pass | one function, one test | aws-cloudformation__cfn-lint-4023 | 2 | 1 | {gold, mini} {ami} |
| both pass | one function, one test | dynaconf__dynaconf-1241 | 7 | 1 | all different |
| both pass | one function, one test | matplotlib__matplotlib-29537 | 2 | 1 | {gold, ami} {mini} |
| both pass | one function, several tests | qtile__qtile-5154 | 4 | 4 | {gold, ami} {mini} |
| both pass | one function, several tests | run-llama__llama_deploy-384 | 3 | 3 | {gold, ami} {mini} |
| both pass | several functions, one test | pallets__flask-5626 | 97 | 1 | all different |
| both pass | several functions, one test | wireservice__csvkit-1274 | 12 | 1 | all different |
| both pass | several functions, several tests | beeware__briefcase-2088 | 12 | 7 | {mini, ami} {gold} |
| both pass | several functions, several tests | pybamm-team__pybamm-4644 | 8 | 8 | all different |
| both pass | several functions, several tests | streamlink__streamlink-6361 | 20 | 2 | all different |
| one passes (mini) | one function, one test | aws-cloudformation__cfn-lint-3855 | 10 | 1 | all different |
| one passes (mini) | one function, one test | ipython__ipython-14822 | 12 | 1 | all different |
| one passes (mini) | one function, several tests | privacyidea__privacyidea-4233 | 2 | 7 | {gold, mini} {ami} |
| one passes (mini) | several functions, one test | pybamm-team__pybamm-4865 | 22 | 1 | all different |
| one passes (mini) | several functions, several tests | conan-io__conan-17301 | 8 | 2 | all different |
| one passes (ami) | one function, one test | reata__sqllineage-661 | 12 | 1 | {gold, ami} {mini} |
| one passes (ami) | one function, several tests | koxudaxi__datamodel-code-generator-2259 | 18 | 3 | all different |
| one passes (ami) | several functions, one test | keras-team__keras-21072 | 35 | 1 | all different |
| one passes (ami) | several functions, several tests | pydata__xarray-9586 | 14 | 4 | all different |
| one passes (ami) | several functions, several tests | streamlink__streamlink-6381 | 217 | 4 | {gold, ami} {mini} |
| none pass | one function, one test | deepset-ai__haystack-8879 | 28 | 1 | all different |
| none pass | one function, one test | dynaconf__dynaconf-1238 | 13 | 1 | all different |
| none pass | one function, one test | fonttools__fonttools-3682 | 10 | 1 | all different |
| none pass | one function, several tests | conan-io__conan-17366 | 1 | 2 | all different |
| none pass | one function, several tests | streamlink__streamlink-6338 | 7 | 13 | all different |
| none pass | several functions, one test | pdm-project__pdm-3250 | 22 | 1 | all different |
| none pass | several functions, one test | sphinx-doc__sphinx-13253 | 93 | 1 | all different |
| none pass | several functions, several tests | flexget__flexget-4244 | 24 | 28 | all different |
| none pass | several functions, several tests | instructlab__instructlab-2927 | 44 | 21 | all different |
| none pass | several functions, several tests | modelcontextprotocol__python-sdk-222 | 33 | 9 | all different |

*How to read:* "Identical patches" shows which patches of the task are identical (exact or Type-1), from part 3; for
example, `{gold, ami} {mini}` means ami's patch is gold's fix and mini's differs.

**In short:**
- **Pairs:** the 30 tasks give 90 pairs. 8 are identical (1 exact, 7 Type-1) and need no differential test
  generation; they can serve as negative controls. 6 are Type-2 near misses, and 76 are different.
- **What each class's pairs are:**
  - in **both pass**, all three patches pass;
  - in **one passes**, gold and the passing agent pass, and the other agent fails;
  - in **none pass**, gold passes and both agents fail.
- **Repositories:** 24, with no repeat inside a class.
- **Overlap with the earlier PatchDiff sample:** 2 tasks (csvkit-1274, pybamm-4644). Their earlier results give a
  check of the new runs.
- **Weights:** a result can be generalized to a whole class with the weights in
  [`5_sampling/sample.csv`](5_sampling/sample.csv).
