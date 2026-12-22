# PatchDiffTest: design

PatchDiffTest generates **differential tests** for pairs of patches that solve the same software issue, and validates
them. A differential test runs the same code under two patches and passes with one and fails with the other, so it
makes a behavioural difference between the patches visible. This document fixes the design of the module before it
is built and run. The analysis of its results is a separate, later part.

## 1. Goal and motivation

**Tests that a patch passes do not show that the patch is correct.**
- In automated program repair, many generated patches pass the project's tests and are still wrong. Studies call them
  plausible but incorrect, or overfitting, patches ([Qi et al. 2015](https://doi.org/10.1145/2771783.2771791) (not
  read in full); [Smith et al. 2015](https://doi.org/10.1145/2786805.2786825) (not read in full)).
- Benchmarks of coding agents judge a patch the same way. In SWE-bench-Live, a patch counts as resolving an issue when
  the FAIL_TO_PASS tests pass and the PASS_TO_PASS tests do not regress
  ([Zhang et al. 2025](https://doi.org/10.52202/085713-4923)).
- Two patches that both pass can therefore still behave differently, and a patch that fails may differ from a passing
  one in more ways than the benchmark's tests show.

**Generated tests can expose such differences.**
- Differential testing runs the same input on comparable implementations and compares their results
  ([McKeeman 1998](#references) (not read in full)).
- In program repair, generated tests have been used to tell overfitting patches from correct ones
  ([Xin & Reiss 2017](https://doi.org/10.1145/3092703.3092718) (not read in full);
  [Xiong et al. 2018](https://doi.org/10.1145/3180155.3180182) (not read in full)).
- For coding agents, UTBoost generates additional tests for SWE-bench and runs them on the gold patch and on agents'
  passing patches. It reports that 28.4% of passing patches in SWE-bench Lite and 15.7% in SWE-bench Verified fail the
  added tests ([Yu et al. 2025](https://doi.org/10.18653/v1/2025.acl-long.189)).
- **PatchDiff** generates tests that tell an agent's passing patch apart from the developer's patch on SWE-bench
  Verified. It reports that 29.6% of passing patches behave differently from the developer's patch
  ([Wang, Pradel & Liu 2026](https://doi.org/10.1145/3744916.3764576)).

**What PatchDiffTest explores.** PatchDiffTest builds on PatchDiff's prompts and its idea of targeting functions
through the developer tests' call traces. It explores four questions that PatchDiff's design leaves open:

1. **Beyond passing patches.** PatchDiff compares passing patches with the developer's patch. PatchDiffTest also
   compares an agent's failing patch with the gold patch and two agents' patches with each other. This covers tasks
   that both agents solve, only one solves, or neither solves.
2. **How far a reported difference can be trusted.** Two kinds of built-in controls measure this:
   - **Pairs of identical patches** (negative controls) can't behave differently, so any difference reported there is
     a false positive.
   - **Pairs where one patch passes and the other fails** (positive controls) are known to differ, so how often a
     difference is found there measures sensitivity.
3. **Whether a difference rests on public behaviour.** A test can differ because it reads private state or replaces
   the project's own code, which may not reflect behaviour a user can observe. PatchDiffTest states validity rules in
   the prompt, checks every test against them, and reports differences that rest only on such tests separately.
4. **Whether all changed code is tested.** Two patches often change different functions. PatchDiffTest takes its
   targets from the changes of both patches and records which targets the generated tests actually reach.

## 2. Summary

For every pair of patches of a task, PatchDiffTest:
1. prepares the patches and pairs;
2. checks statically whether the two patches are identical;
3. runs the benchmark's tests and the developer tests to find out which patches pass and which functions to target;
4. lets an LLM agent write tests that run under both patches and differ between them;
5. validates those tests by repeated runs under the base commit and both patches, and by a check of what they access.

Each pair ends with one result (valid difference, flagged difference only, no difference or error) and one role
(negative control, pass × pass, pass × fail or fail × fail). In this study the module runs on 30 SWE-bench-Live lite
tasks with three patches each: gold, mini-SWE-agent and ami-agent, giving 90 pairs.

## 3. Comparison with PatchDiff

The PatchDiff column follows the paper ([Wang, Pradel & Liu 2026](https://doi.org/10.1145/3744916.3764576)).

**Data and pairs**

| | PatchDiff | PatchDiffTest |
|---|---|---|
| Benchmark | SWE-bench Verified, 500 tasks | SWE-bench-Live lite, 30 tasks drawn by stratified sampling |
| Patches | the developer's patch and one passing patch per task from each of three tools (CodeStory, LearnByInteract, OpenHands) | the gold patch and one patch per task from each of two agents (mini-SWE-agent, ami-agent), passing or failing |
| Pairs | agent × developer | gold × agent and agent × agent |

**Static filtering**

| | PatchDiff | PatchDiffTest |
|---|---|---|
| Rule | skips pairs that are syntactically identical when comments are ignored | Type-1 clone check: identical after removing comments, whitespace and line breaks, with Python indentation kept ([Roy et al. 2009](https://doi.org/10.1016/j.scico.2009.02.007)) |
| Identical pairs | skipped | kept, as negative controls |

**Targets**

| | PatchDiff | PatchDiffTest |
|---|---|---|
| Source | call traces of the developer tests, run on both versions | call traces of the developer tests, run under base and both patches |
| Target | a function that is changed by the patch or calls a changed function, is not in a test file, and is called directly by a developer test | the public entry point through which a developer test reaches a function changed by **either** patch; the changed function itself if no test reaches it |
| How many | the 10 candidates with the shortest traces, one prompt each | the same ranking, at most 10, all in one agent run |

**Prompt and context**

| | PatchDiff | PatchDiffTest |
|---|---|---|
| Content | target, both patches, related code, shortest call traces | PatchDiff's prompts, with all targets, the validity rules and how to use the environment added |
| Issue text | not given | not given |
| Patch names | developer's patch and generated patch | Patch 1 and Patch 2, in an order drawn at random once per pair; no hint which is gold or which passes |
| Benchmark tests | not given | not given; the test patch is never in the generation container |

**Generator**

| | PatchDiff | PatchDiffTest |
|---|---|---|
| Model | gpt-4o-mini, temperature 1 | gpt-6.1-sol (to be revisited) |
| Mode | 10 responses per target in one request | an agent (mini-SWE-agent, [Yang et al. 2024](https://doi.org/10.52202/079017-1601)) with a `difftest` command |
| Feedback | the harness runs the tests; a file whose tests fail under both patches is repaired, for 2 cycles | the agent runs its tests under both patches as often as it needs within its step and cost limits |
| Runs per pair | 10 responses per target | 1 run (repeated runs for stability are left for later) |

**Validation**

| | PatchDiff | PatchDiffTest |
|---|---|---|
| Target check | drops tests whose first production function in the trace is not the target | records which targets each test reaches (coverage), without dropping tests |
| Reruns | 20 runs under each patch; kept if it passes all 20 under one patch and fails at least once under the other | 5 runs under base, Patch 1 and Patch 2; a test counts only if its outcome is the same in all 5 runs of each version ([Luo et al. 2014](https://doi.org/10.1145/2635868.2635920) (not read in full)) |
| Base commit | not run | run, to show which patch changed the original behaviour |
| Test validity | not checked | static check of every test: private state, patching the project's own code, reading source files |
| Result | differentiating test found or not | valid difference, flagged difference only, no difference, error |

**Controls**

| | PatchDiff | PatchDiffTest |
|---|---|---|
| Negative controls | none (identical pairs are skipped) | identical pairs |
| Positive controls | none (all patches pass) | pass × fail pairs |

## 4. Pipeline

![PatchDiffTest pipeline](figures/F0_pipeline.png)

*How to read:* the five stages run from top to bottom. Text on the left is what a stage reads, text on the right what
it writes. Colours show what a stage needs: Python only, Docker, or Docker and the LLM.

**How the stages work together.**
- **Stages 2 and 3 decide what each pair means.** Stage 2 marks the identical pairs (negative controls), and stage 3
  marks which patches pass, so which pairs are positive controls.
- **Stage 3 also gives stage 4 its targets** and example tests.
- **Stage 5 turns the agent's claim into evidence:** only differences that are stable and pass the validity check
  count as valid.
- **Every stage writes its own folder and skips work that is already done,** so the stages can be run, pushed and
  checked one at a time.
- **The module reads only the dataset, the agents' prediction files and its config.** Every other input is produced by
  an earlier stage of the module.

## 5. Stages

### Stage 1: prepare

![Stage 1](figures/F1_prepare.png)

- **Why:** every later stage works from one fixed set of patches and pairs. The random Patch 1 / Patch 2 order keeps
  the generator from learning which patch is gold.
- **Normalization of agent patches** (configurable per agent):
  - repair hunks whose trailing blank context lines were stripped;
  - drop changes to files that the task's test patch also changes, because the benchmark applies the test patch first
    and such changes would overwrite its tests.
- **Dataset fields read:** `instance_id`, `repo`, `patch`, `test_patch`.

### Stage 2: static check

![Stage 2](figures/F2_static.png)

- **Why:** a pair whose code is identical can't behave differently. Instead of skipping it, PatchDiffTest keeps it as
  a negative control, so the false-positive rate of the rest of the pipeline can be measured.
- **Identity rule:** a Type-1 clone ([Roy et al. 2009](https://doi.org/10.1016/j.scico.2009.02.007)):
  - only the code files of the patch are compared;
  - comments, whitespace outside string literals and line breaks are removed;
  - in Python the indentation of a line is kept, because it is syntax;
  - a removed line that comes back unchanged after this is not a change.
- **Changed functions:** the functions each patch adds, changes or removes, which stage 3 uses to find targets.
- **Dataset fields read:** none.

### Stage 3: baseline runs

![Stage 3](figures/F3_baseline.png)

- **3a Benchmark run.** The test patch and each patch are applied, then the FAIL_TO_PASS and PASS_TO_PASS tests run,
  as in the SWE-bench-Live evaluation ([Zhang et al. 2025](https://doi.org/10.52202/085713-4923)).
  - A patch passes when all of these tests pass. This gives each pair its role and each task its outcome class (both
    agents pass, one passes, none passes).
  - This is the only place the test patch is used, in containers of its own.
- **3b Developer suite.** The project's existing tests run under base, Patch 1 and Patch 2, with call tracing and
  without the test patch. This shows:
  - which tests reach a changed function, and through which public entry point (the targets);
  - example tests and traces for the prompt;
  - any developer test that already behaves differently under the two patches.
- **Why:** 3a gives the ground truth for the positive controls inside the module. 3b tells the generator where to aim
  and how the project's tests are written, as in PatchDiff.
- **Dataset fields read:** `docker_image`, `base_commit`, `test_cmds`, `rebuild_cmds`, `log_parser`; in 3a also
  `test_patch`, `FAIL_TO_PASS`, `PASS_TO_PASS`.

### Stage 4: generate

![Stage 4](figures/F4_generate.png)

- **Container:**
  - `/testbed` with the base commit and no test patch;
  - `/patch1` and `/patch2`, copies with each patch applied;
  - `/work` for the agent's files;
  - the `difftest` command, which runs a test file under Patch 1 and Patch 2 and shows each test's outcome under both.
- **Agent:** mini-SWE-agent with the prompt of section 7, limited by steps, cost and time. It finishes with
  `/work/test_diff.py` or `NO_DIFFERENCE_FOUND` and a one-line reason.
- **Why an agent:** it can run its tests under both patches and revise them before it submits, instead of relying on
  one answer and a fixed number of repair cycles.
- **Dataset fields read:** `docker_image`, `test_cmds`, `rebuild_cmds`.

### Stage 5: validate

![Stage 5](figures/F5_validate.png)

- **Reruns:** in fresh containers, the submitted file runs 5 times each under base, Patch 1 and Patch 2.
  - A test is stable when its outcome is the same in all 5 runs of a version.
  - A test differs when it is stable under both patches and its outcomes differ.
  - Tests that are not stable are flaky and do not count.
- **Base run:** shows which patch changed the original behaviour and which kept it, for example whether a difference
  comes from a fix or from a regression.
- **Validity check:** every test is read for the patterns of section 6. A test that breaks a rule is kept but flagged.
- **Coverage:** each test is traced, so it is recorded which targets the tests reached.
- **Dataset fields read:** `docker_image`, `test_cmds`, `rebuild_cmds`.

## 6. Definitions

**Pair roles**

| Role | Meaning |
|---|---|
| negative control | the two patches are identical (stage 2) |
| pass × pass | both patches pass the benchmark run |
| pass × fail | one passes, one fails: a positive control, as a difference is known to exist |
| fail × fail | both patches fail |

**Pair results** (the first that applies)

| Result | Meaning |
|---|---|
| error | nothing usable ran: setup failed, the agent ended without a test file, or the file can't be collected under either patch |
| valid difference | at least one differing test passes the validity check |
| flagged difference only | there are differing tests, but every one breaks a validity rule |
| no difference | the agent found none, every test behaves the same under both patches, or the only differences were flaky |

**Validity rules** (stated in the prompt, checked in stage 5)

| Rule | A test breaks it when it |
|---|---|
| V1 private state | reads or asserts a private attribute or function of the project (a name starting with one underscore) |
| V2 replaced project code | patches or mocks a function, class or module of the project itself |
| V3 source reading | reads or parses the project's source files instead of running them |

Replacing a dependency with a test double is a common testing practice
([Spadini et al. 2017](https://doi.org/10.1109/MSR.2017.61) (not read in full)). V2 applies only to the project's own
code, because a test that replaces it no longer runs the behaviour the patches changed. Whether a test's inputs are
ones the software accepts can't be checked statically; the prompt asks for inputs allowed by the function's
signature, docstrings, the developer tests and the project's documentation.

## 7. Prompt

- **Base:** PatchDiff's system prompt and user prompt, kept as versioned templates.
- **Added to PatchDiff's user prompt:**
  - all targets of the pair, with a request for at least one test per target;
  - the validity rules of section 6;
  - how to use the environment and `difftest`;
  - the two ways to finish.
- **Not given:** the issue text, the test patch, the benchmark's test lists, which patch is gold, and which patch
  passes.
- **Version:** every run records the prompt version.

## 8. Settings

| Setting | Value |
|---|---|
| Model | `openai/gpt-6.1-sol` |
| Agent limits | 150 steps, $1.00, 1 hour per run |
| Targets per pair | at most 10 |
| Reruns in validation | 5 per version (base, Patch 1, Patch 2) |
| Docker resources | 4 CPUs and 16 GB per container |
| Seed | 0 (Patch 1 / Patch 2 order) |
| Runs per pair | 1 |

## 9. Threats to validity and what is left for later

- **One run per pair.** LLM generation is random; a single run can miss a difference that another run would find.
  Repeated runs for stability are planned.
- **One generator model**, from the same family as one of the agents (mini-SWE-agent uses gpt-6.1-sol). A model from
  another family, or several, is planned.
- **Five reruns** detect most flaky tests but not all; PatchDiff used 20.
- **The validity check is a static heuristic.** It catches the listed patterns, not every invalid test, and can't
  judge whether inputs are valid.
- **Targets depend on the developer tests.** A changed function that no developer test reaches is targeted directly,
  without an example of how to call it.
- **The benchmark run is a new run** on our server; a patch's pass or fail can differ from earlier evaluations if a
  test is nondeterministic.
- **Left for the next part:** comparison with a PatchDiff baseline, labelling of the differences by two raters, and
  the analysis of the results.

## References

- McKeeman, W. M. (1998). Differential testing for software. *Digital Technical Journal*, 10(1), 100–107.
  (not read in full)
- Luo, Q., Hariri, F., Eloussi, L., & Marinov, D. (2014). An empirical analysis of flaky tests. *FSE 2014*, 643–653.
  https://doi.org/10.1145/2635868.2635920 (not read in full)
- Qi, Z., Long, F., Achour, S., & Rinard, M. (2015). An analysis of patch plausibility and correctness for
  generate-and-validate patch generation systems. *ISSTA 2015*, 24–36. https://doi.org/10.1145/2771783.2771791
  (not read in full)
- Roy, C. K., Cordy, J. R., & Koschke, R. (2009). Comparison and evaluation of code clone detection techniques and
  tools: A qualitative approach. *Science of Computer Programming*, 74(7), 470–495.
  https://doi.org/10.1016/j.scico.2009.02.007
- Smith, E. K., Barr, E. T., Le Goues, C., & Brun, Y. (2015). Is the cure worse than the disease? Overfitting in
  automated program repair. *ESEC/FSE 2015*, 532–543. https://doi.org/10.1145/2786805.2786825 (not read in full)
- Spadini, D., Aniche, M., Bruntink, M., & Bacchelli, A. (2017). To mock or not to mock? An empirical study on mocking
  practices. *MSR 2017*, 402–412. https://doi.org/10.1109/MSR.2017.61 (not read in full)
- Wang, Y., Pradel, M., & Liu, Z. (2026). Are "solved issues" in SWE-bench really solved correctly? An empirical study.
  *ICSE 2026*. https://doi.org/10.1145/3744916.3764576
- Xin, Q., & Reiss, S. P. (2017). Identifying test-suite-overfitted patches through test case generation. *ISSTA 2017*, 226–236.
  https://doi.org/10.1145/3092703.3092718 (not read in full)
- Xiong, Y., Liu, X., Zeng, M., Zhang, L., & Huang, G. (2018). Identifying patch correctness in test-based program
  repair. *ICSE 2018*, 789–799. https://doi.org/10.1145/3180155.3180182 (not read in full)
- Yang, J., Jimenez, C. E., Wettig, A., et al. (2024). SWE-agent: Agent-computer interfaces enable automated software
  engineering. *NeurIPS 2024*. https://doi.org/10.52202/079017-1601 (not read in full)
- Yu, B., Zhu, Y., He, P., et al. (2025). UTBoost: Rigorous evaluation of coding agents on SWE-Bench. *ACL 2025*,
  3762–3774. https://doi.org/10.18653/v1/2025.acl-long.189
- Zhang, L., He, S., Zhang, C., et al. (2025). SWE-bench goes live! *NeurIPS 2025*, 163347–163372.
  https://doi.org/10.52202/085713-4923

Figures are drawn by [`make_figures.py`](make_figures.py).
