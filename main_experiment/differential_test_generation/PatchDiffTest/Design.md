# PatchDiffTest: Design of a Differential Test Generation Pipeline for Patch Pairs

PatchDiffTest generates and validates **differential tests** for pairs of patches that address the same software
issue. A differential test is executed against two versions of a program and passes under one version while failing
under the other; it therefore exhibits a behavioural difference between the two patches. This document specifies the
design of PatchDiffTest, the rationale for each design decision, and its relation to prior work.

## 1. Background and Motivation

### 1.1 Plausible but incorrect patches

Test-based evaluation accepts a patch when it passes a given set of tests. Because test suites rarely specify the
intended behaviour completely, a patch that passes them may still be incorrect. In automated program repair (APR),
patches that pass the validation suite are called *plausible*, and plausible patches that do not fix the defect are
called *overfitting*. Qi et al. ([2015](https://doi.org/10.1145/2771783.2771791)) showed that the large majority of
patches reported by three generate-and-validate repair systems were incorrect, and that most of them were equivalent to
a modification that deletes functionality. Smith et al. ([2015](https://doi.org/10.1145/2786805.2786825)) evaluated
repaired programs on test suites independent of those used during repair and found that, for programs that already
pass most tests, repair tools are as likely to break tests as to fix them. Martinez et al.
([2017](https://doi.org/10.1007/s10664-016-9470-4)) manually assessed 84 patches generated for Defects4J and found that
only 9 bugs were repaired correctly, attributing the gap to under-specified bugs whose test suites accept trivial or
incorrect patches.

The same concern applies to benchmarks for LLM-based coding agents. In SWE-bench
([Jimenez et al., 2024](https://arxiv.org/abs/2310.06770)), a generated patch is considered to resolve an issue when it
applies and all tests associated with the task pass; each task contains at least one *fail-to-pass* test whose status
changes from failing to passing under the developer's patch. SWE-bench-Live
([Zhang et al., 2025](https://doi.org/10.52202/085713-4923)) follows this criterion: a patch resolves a task when its
FAIL_TO_PASS tests pass and its PASS_TO_PASS tests do not regress. Several studies report that this criterion admits
incorrect patches. Aleithan et al. ([2024](https://arxiv.org/abs/2410.06992)) manually screened the patches of a
leading agent on SWE-bench and judged 31.08% of the passing patches suspicious because of weak tests. UTBoost
([Yu et al., 2025](https://doi.org/10.18653/v1/2025.acl-long.189)) generated additional tests and found that 28.4% of
the passing patches on SWE-bench Lite and 15.7% on SWE-bench Verified fail them. Wang et al.
([2026](https://doi.org/10.1145/3744916.3764576)) found that 7.8% of passing patches on SWE-bench Verified fail when
all developer tests of the repository are executed, and that 29.6% behave differently from the developer's patch under
generated tests.

### 1.2 Generating tests that compare program versions

Comparing two versions of a program on the same input is a long-standing way to obtain a test oracle without a
specification. Barr et al. ([2015](https://doi.org/10.1109/TSE.2014.2372785)) classify such *derived* oracles: a
*pseudo-oracle* is an alternative version of the program whose outputs are compared with those of the program under
test, and in regression testing the previous version serves as the oracle for functionality that a modification is not
meant to change. In industrial practice, differential tests run a verified *base* version and a modified *test*
version on the same input and compare their outputs; Gulzar et al. ([2019](https://doi.org/10.1109/icse-seip.2019.00016))
report that this practice supplements unit and integration tests at Google, and that differential tests can produce
noisy and flaky outcomes.

In APR, test generation has been used to expose overfitting patches. DiffTGen
([Xin & Reiss, 2017](https://doi.org/10.1145/3092703.3092718)) generates test inputs that exercise the syntactic
differences between the faulty and the patched program, compares their outputs, and asks an oracle to judge the
differing outputs; it identified 39 of 79 likely overfitting patches. PATCH-SIM
([Xiong et al., 2018](https://doi.org/10.1145/3180155.3180182)) generates test inputs and compares test executions
before and after patching; it filtered out 56.3% of the incorrect patches in its dataset without rejecting a correct
patch.

LLMs have recently been applied to differential test generation. Differential Prompting
([Li et al., 2023](https://doi.org/10.1109/ASE56229.2023.00089)) found that ChatGPT, prompted directly, finds correct
failure-inducing tests for only 28.8% of buggy programs, and that guiding it to the nuances between a buggy program and
an inferred correct version raises the success rate to 75.0% on QuixBugs. Mokav
([Etemadi et al., 2025](https://doi.org/10.1016/j.jss.2025.112571)) searches for *difference exposing tests* between two
program versions by prompting an LLM iteratively with execution feedback; it finds such tests for 81.7% of 1,535
program pairs, compared with 37.3% for Differential Prompting and 4.9% for Pynguin, and attributes its effectiveness to
the iterative, execution-driven feedback. DiffSpec ([Rao et al., 2025](https://arxiv.org/abs/2410.04249)) uses natural
language specifications and code artifacts to guide an LLM towards tests that reveal behavioural differences between
implementations of the same specification. General-purpose test generators for Python, such as the search-based Pynguin
([Lukasczyk & Fraser, 2022](https://doi.org/10.1145/3510454.3516829)) and the LLM-based, coverage-guided CoverUp
([Pizzorno & Berger, 2025](https://doi.org/10.1145/3729398)), aim at high code coverage of a single version rather than
at differences between two versions.

A related line of work generates tests from issue reports. LIBRO
([Kang et al., 2023](https://doi.org/10.1109/ICSE48619.2023.00194)) prompts an LLM with a bug report to produce
bug-reproducing tests, and SWT-Bench ([Mündler et al., 2024](https://arxiv.org/abs/2406.12952)) evaluates code agents on
turning SWE-bench issues into fail-to-pass tests, finding that agents designed for code repair perform well at this
task and that the generated tests can filter proposed fixes. These approaches target the behaviour described in the
issue; differential testing targets any behaviour in which two patches differ.

### 1.3 PatchDiff

PatchDiff ([Wang et al., 2026](https://doi.org/10.1145/3744916.3764576)) applies differential testing to SWE-bench. For
each passing patch of an agent, it generates tests that distinguish the patch from the developer's patch on SWE-bench
Verified. It identifies *target functions* from the call traces of all developer tests, run with the test patch and
either patch applied: a target is a non-test function that a developer test calls directly and that is, or directly or
indirectly calls, a function modified by either patch. For each of at most 10 targets, it prompts an LLM (gpt-4o-mini,
temperature 1) with the target, both patches, contextual code and the shortest call traces, and requests 10 responses.
Test files that fail to differentiate and contain tests failing under both patches are repaired for two cycles, using
their results under the developer's patch. Tests whose directly invoked function is not a target are discarded, and a
test is kept only if it passes all 20 runs under one patch and fails at least once under the other. PatchDiff found
differentiating tests for 29.6% of 877 passing patches of three agents, while Pynguin and CoverUp found none for the 133
patches on which they were compared. A manual analysis of 77 of these patches classified 22 as incorrect, 4 as correct
and 51 (66.2%) as of uncertain correctness; two of the correct patches had been flagged only by tests relying on
illegitimate inputs, for which the expected behaviour of the program is undefined. The detection rate depended on the model: on sampled patches it was 28.0% with gpt-4o-mini,
39.0% with DeepSeek-V3 and 47.7% with Qwen3.

### 1.4 Open questions and research goals

PatchDiff shows that LLM-generated differential tests reveal behavioural differences that benchmark tests miss.
PatchDiff and UTBoost leave four questions open, which PatchDiffTest explores.

- **RG1: Patches beyond plausible ones.** PatchDiff and UTBoost compare passing patches with the developer's patch.
  Differences between a failing patch and the developer's patch, and between the patches of two agents, are not
  studied. PatchDiffTest compares all pairs among the gold patch and the patches of two agents, whether they pass or
  fail the benchmark.
- **RG2: Trust in a reported difference.** Neither PatchDiff nor UTBoost includes pairs whose answer is known in
  advance, so how often a reported difference does not exist, or an existing difference is missed, is not measured.
  PatchDiffTest includes pairs of identical patches as negative controls and pairs in which one patch passes and the
  other fails as positive controls, which allows the false-positive rate and the sensitivity of the pipeline to be
  estimated.
- **RG3: Validity of differentiating tests.** PatchDiff observed differentiating tests that rely on illegitimate
  inputs, and Mokav distinguishes functional differences (different outputs) from execution differences (different
  internal values). PatchDiffTest states validity rules in the prompt, checks every generated test against them, and
  reports differences supported only by tests that violate them separately.
- **RG4: Coverage of the changed code.** In PatchDiff's analysis, 27.3% of the suspicious patches contain semantic
  changes that the developer's patch does not make, and 20.8% have no change aligned with it, so differences often lie
  in code that only one patch changes. PatchDiff derives targets from the functions modified by either patch, but only
  from those that developer tests reach, and it discards generated tests whose directly invoked function is not a
  target; how much of the changed code the retained tests exercise is not reported. PatchDiffTest also targets changed
  functions that no developer test reaches, keeps tests that reach a target indirectly, and records which targets the
  generated tests reach.

## 2. Overview

![Figure 1: PatchDiffTest pipeline](figures/F1_pipeline.png)

*Figure 1. The PatchDiffTest pipeline. Each stage reads dataset fields (blue rectangles), input files (blue
documents) or artifacts of earlier stages (white documents), and writes artifacts. The configuration file is read by
every stage and is shown at stage 1 only.*

PatchDiffTest consists of five stages. **Prepare** builds the three patches of each task and the three pairs among
them. **Static check** marks pairs whose code changes are identical. **Baseline runs** determine, in Docker containers,
which patches pass the benchmark tests and which changed functions the developer tests reach through which entry
points. **Generate** lets an LLM agent write tests that run under both patches of a pair and behave differently.
**Validate** re-executes these tests repeatedly under the base commit and both patches, checks their validity, and
assigns each pair one result. The module reads only the SWE-bench-Live dataset, the agents' prediction files and its
configuration; every other input is produced by an earlier stage.

![Figure 2: Artifact flow](figures/F2_artifact_flow.png)

*Figure 2. Artifacts written (filled circle) and read (open circle) by each stage.*

In this study, PatchDiffTest is applied to 30 SWE-bench-Live lite tasks with three patches each: the gold patch and the
patches of mini-SWE-agent and ami-agent, giving 90 pairs.

## 3. Positioning

### 3.1 Related approaches

Table 1 places PatchDiffTest among approaches that generate tests to compare program versions or patches.

**Table 1.** Approaches that generate tests to compare versions or patches.

| Approach | Versions compared | Test generator | Oracle for a difference | Controls |
|---|---|---|---|---|
| DiffTGen (Xin & Reiss, 2017) | faulty × patched program | search-based test generator | differing outputs judged by an oracle | none |
| PATCH-SIM (Xiong et al., 2018) | program before × after patching | test-input generator | similarity of test executions | none |
| Differential Prompting (Li et al., 2023) | buggy program × inferred correct version | ChatGPT | output of the inferred version | none |
| Mokav (Etemadi et al., 2025) | two program versions | LLM with iterative execution feedback | different outputs | none |
| UTBoost (Yu et al., 2025) | gold patch × passing agent patch | LLM-based test generator | the two patches should behave identically | none |
| PatchDiff (Wang et al., 2026) | developer patch × passing agent patch | LLM, 10 responses per target, 2 repair cycles | passes under one patch, fails under the other | none |
| **PatchDiffTest** | **gold and two agents, all pairs, passing or failing** | **LLM agent with execution feedback** | **stable outcome difference under the two patches, with the base-commit outcome recorded** | **identical pairs (negative), pass × fail pairs (positive)** |

### 3.2 Comparison with PatchDiff

PatchDiffTest builds on PatchDiff. Table 2 lists, for each design dimension, PatchDiff's choice, PatchDiffTest's
choice, whether PatchDiffTest **adopts**, **extends** or **changes** it, and the rationale.

**Table 2.** PatchDiffTest compared with PatchDiff.

| Dimension | PatchDiff | PatchDiffTest | Relation | Rationale |
|---|---|---|---|---|
| Benchmark | SWE-bench Verified | SWE-bench-Live lite | changes | recent issues reduce the risk of contamination (Zhang et al., 2025) |
| Pairs | passing agent patch × developer patch | all pairs among gold, mini-SWE-agent and ami-agent, passing or failing | extends | RG1 |
| Identical pairs | skipped (syntactically identical apart from comments) | kept as negative controls (Type-1 clones) | extends | RG2; clone definition of Roy et al. (2009) |
| Pass/fail of patches | given (only passing patches) | computed in the module (stage 3a) | extends | defines pair roles and positive controls (RG1, RG2) |
| Source of targets and examples | developer tests with the test patch applied | developer tests without the test patch | changes | the generator sees what the agents saw when they wrote their patches (Section 5.3) |
| Targets | non-test functions called directly by a developer test that are, or reach, a function modified by either patch; ranked by trace length; at most 10, one prompt each | the same entry points, plus changed functions that no developer test reaches; chosen in rounds over the changed functions, at most 3 entry points per changed function and 10 in all; all in one agent run | extends | RG4 |
| Issue text | not given | not given | adopts | the goal is any behavioural difference, not reproduction of the issue (Section 5.4) |
| Patch roles | the developer's patch is always shown as Patch 1; the repair step aligns tests with it | Patch 1 and Patch 2 in random order; gold and pass/fail not disclosed | changes | prevents the generator from treating one patch as the reference |
| Generator | single requests, 10 responses, 2 repair cycles | an agent that runs its tests under both patches until it submits | changes | execution feedback drives effective difference-exposing test generation (Etemadi et al., 2025) |
| Prompt | per target: compare the patches by chain-of-thought, then write a test file | adapted from PatchDiff: a written analysis of the difference first, all targets, assertions from observed behaviour, deterministic tests, a report per target | extends | Section 7 |
| Feedback during generation | test results under the developer's patch in the repair step | outcomes under base, Patch 1 and Patch 2, with V1–V3 warnings, at every run of `difftest` | extends | the base outcome shows which patch changes the original behaviour (Barr et al., 2015) |
| Model | gpt-4o-mini | gpt-6.1-sol | changes | detection depends on the model (Wang et al., 2026); recorded as a setting |
| Tests whose directly invoked function is not a target | removed | kept; reached targets recorded as coverage | changes | a difference reached through another public entry point is still observable behaviour |
| Flaky tests | 20 runs per patch | 10 runs per version | changes | rerunning is the most common approach against flaky tests (Luo et al., 2014); 10 runs under each of three versions trade detection of rare flakiness for cost |
| Base commit | generated tests not run on it | each generated test also runs on the base commit | extends | the previous version is the oracle for unchanged behaviour (Barr et al., 2015) |
| Test validity | no automatic check beyond the target filter | rules V1–V3 checked statically; minor differences marked | extends | RG3 |
| Pair result | differentiating test found or not | valid difference, flagged difference only, no difference, error | extends | RG2, RG3 |

## 4. Definitions

**Patch.** For each task, the *gold* patch is the developer's code change from the dataset field `patch`; the *mini*
and *ami* patches are the code changes submitted by mini-SWE-agent and ami-agent.

**Pair.** An unordered pair of patches of the same task: gold × mini, gold × ami and mini × ami. For execution, one
patch of a pair is shown as *Patch 1* and the other as *Patch 2*, in an order drawn at random once per pair.

**Outcome class.** A task belongs to *both pass*, *one passes* or *none pass*, depending on how many of the two agent
patches pass the benchmark run of stage 3a.

**Pair role.** Each pair has one role; an identical pair is a negative control whatever its benchmark results.

| Role | Definition |
|---|---|
| negative control | the two patches are identical (stage 2) |
| pass × pass | both patches pass the benchmark run |
| pass × fail | one patch passes and the other fails; a positive control, since the benchmark tests already distinguish them |
| fail × fail | both patches fail the benchmark run |

**Target.** A non-test function that a developer test calls directly and that is, or reaches, a function that either
patch adds, modifies or deletes (an *entry point*); for a changed function that no developer test reaches, the changed
function itself.

**Outcome.** The result of one test in one run: *passed*, *failed* (an assertion does not hold), *error* (an
exception other than an assertion failure) or *skipped*.

**Stable and differing tests.** A generated test is *stable* under a version (base, Patch 1 or Patch 2) when all ten
runs under that version have the same outcome. It *differs* when it is stable under both patches and its outcomes
under Patch 1 and Patch 2 are different.

**Marks.** A differing test is marked when its difference is likely to be minor: when it lies only in how the program
presents a result, or only in whether a name exists in the interface. The marks are assigned in stage 5 from the
recorded runs and the test code, not by the agent, and are not stated in the prompt, because a message, a
representation or a new function can be intended behaviour. They do not change the pair result.

| Mark | The difference comes only from |
|---|---|
| message-only | the text of an exception message: under both patches the code raises an exception of the same type, and the test checks the message |
| warning/log-only | a warning or a log record that one patch emits and the other does not, or emits with different text |
| repr-only | the string representation (`str` or `repr`) of an object whose other observed values are equal under both patches |
| missing-API | a function, class, attribute, argument or command-line option of the project that one patch adds and the other lacks: under the other patch the test stops with an `ImportError` or `AttributeError` naming a project module, a `TypeError` for the call's arguments, or the command-line parser's usage error (`SystemExit: 2`) |

**Validity rules.** A differing test is *valid* when it observes behaviour through the project's public interface. The
rules are stated in the prompt and checked statically in stage 5.

| Rule | A test violates it when it | Rationale |
|---|---|---|
| V1 private state | reads, calls or asserts on a private attribute, method or function of the project (a name with one leading underscore; special methods such as `__eq__` are public) | an internal value can differ between two implementations without any difference in observable output; Mokav separates such *execution differences* from *functional differences* (Etemadi et al., 2025) |
| V2 replaced project code | patches or mocks a function, class or module of the project itself; replacing external dependencies, such as the network, the file system or third-party services, is permitted | developers mock dependencies that make testing difficult and prefer not to mock classes that encapsulate domain concepts or rules (Spadini et al., 2017); a test that replaces project code no longer exercises the behaviour that the patches change |
| V3 code inspection | reads or parses the project's source files, or inspects its code objects (for example with `inspect.getsource`, `__code__` or `dis`), instead of executing them; inspecting a signature is permitted, because a signature is part of the interface | the test then depends on the text of a patch rather than on its behaviour |

Whether a test's inputs are legitimate cannot be decided statically; PatchDiff observed differentiating tests that
relied on inputs for which the expected behaviour of the program is undefined (Wang et al., 2026). The prompt therefore
asks for inputs permitted by the function's signature and docstring, the developer tests and the project's
documentation, and the legitimacy of inputs is left to the manual analysis. Since V1–V3 are checked by static
heuristics, their precision is also assessed manually on a sample of flagged and unflagged tests.

**Pair result.** Each pair receives exactly one result, decided in the order of Figure 9.

![Figure 9: Pair result](figures/F9_pair_result.png)

*Figure 9. Decision procedure for the result of a pair.*

| Result | Definition |
|---|---|
| error | the run ended without `NO_DIFFERENCE_FOUND` and without a test file that runs under at least one patch (agent failure, limit reached, or a file that cannot be collected) |
| no difference | the agent reported `NO_DIFFERENCE_FOUND`, or no submitted test differs (including tests whose outcomes are unstable) |
| flagged difference only | at least one test differs, but every differing test violates a validity rule |
| valid difference | at least one differing test satisfies all validity rules |

## 5. Stages

### 5.1 Stage 1: Prepare

![Figure 3: Stage 1](figures/F3_prepare.png)

*Figure 3. Stage 1 reads the gold patch, the agents' predictions and the configuration, and writes the patches and the
pairs.*

Stage 1 takes the gold patch from the dataset and each agent's patch from its prediction file, and forms the three
pairs of each task. Agent patches are normalized as configured per agent: hunks whose trailing context lines were
stripped are repaired, and changes to files that the task's `test_patch` also modifies are dropped, since the
benchmark applies `test_patch` and such changes would otherwise conflict with the benchmark tests. Stages 3b, 4 and 5
apply and show only a patch's code files: test files are left out, so that tests an agent added to its patch are not
taken for developer tests, and documentation files (changelogs, release notes, documentation) are left out, because
they do not change behaviour and would reveal the developer's patch, which usually records its change there. The order in which
the two patches of a pair are presented is drawn once from a fixed seed, so that neither the gold patch nor a passing
patch is systematically shown first.

### 5.2 Stage 2: Static check

![Figure 4: Stage 2](figures/F4_static.png)

*Figure 4. Stage 2 compares the normalized code changes of the two patches of each pair.*

Stage 2 determines whether the code changes of two patches are identical. It applies the Type-1 clone definition of
Roy et al. ([2009](https://doi.org/10.1016/j.scico.2009.02.007)), code fragments that are identical except for
variations in whitespace, layout and comments, to the changed code of each patch:

- only code files are compared; test and documentation files are excluded;
- comments and blank lines are dropped, continuation lines are joined, and whitespace outside string literals is
  ignored;
- the indentation of Python lines is retained, because it is part of the syntax;
- a pair is identical when both patches make the same normalized changes at the same places, that is, in the same
  files and next to the same unchanged lines.

PatchDiff omits generated patches that are syntactically identical to the developer's patch without considering
comments (Wang et al., 2026). PatchDiffTest keeps
them as negative controls: since their code is identical, any difference reported for them is a false positive of the
later stages. Stage 2 also lists the functions each patch adds, modifies or deletes, which stage 3 uses to find targets.

### 5.3 Stage 3: Baseline runs

![Figure 5: Stage 3](figures/F5_baseline.png)

*Figure 5. Stage 3 runs the benchmark tests (3a) and the developer suite with call tracing (3b) in the task image.*

**3a Benchmark run.** For each patch, the patch and then `test_patch` are applied to the base commit and the FAIL_TO_PASS and
PASS_TO_PASS tests are executed with the task's `test_cmds`, following the SWE-bench-Live evaluation (Zhang et al.,
2025). A patch passes when all of these tests pass. A benchmark test that fails under the gold patch in this run fails for
reasons of the environment, such as the current date or a service, and cannot tell patches apart; as in SWE-bench,
which keeps only tests that pass with the gold patch, such tests are left out of the pass check of all three patches
of the task and recorded in `benchmark.csv`. When more than five benchmark tests fail under the gold patch, the
environment of the run itself is broken; such a gold run is discarded and repeated instead. Together with the identical pairs of stage 2, the results determine
the outcome class of each task and the role of each pair. Computing pass/fail within the module makes the positive
controls independent of earlier evaluations.

**3b Developer suite.** The repository's existing tests are executed, without `test_patch`, once on the base commit
and once with each patch applied; as in PatchDiff, each patch's run traces calls to the functions that this patch
changes, and the runs of the two patches of a pair together give the pair's traces. The traces yield, for every changed
function of either patch, the entry points through which developer tests reach it, together with example tests and the
shortest traces. A traced function records at most 20 distinct call stacks per developer test, so that a function
called millions of times does not slow the suite many times over. An entry point is a function: module-level code that runs when a test module is imported is not one.
A trace starts at the test function that made the call; PatchDiff starts it at the first frame of the last test file,
which can be a test helper rather than a test. At most 10 targets are kept per pair, chosen in rounds so that varied
code gets a slot. Entry points are grouped by the changed function their shortest trace reaches. The first round takes
the best entry point of every reached changed function, the one with the fewest non-test functions in its shortest
trace as in PatchDiff; then come the changed functions that no developer test reaches, in the order in which they
appear in Patch 1 and then in Patch 2; later rounds take the second-best entry point of every changed function, the
third, and so on, with at most three entry points per changed function. Between equally short traces, a function
name not yet chosen for that changed function comes first. PatchDiff ranks by trace length alone, so that many entry
points leading to the same code, such as the `launch_new_instance` of each command of a command-line tool, can take
all slots and yield many tests of one difference; the rounds give the slots to more of the changed code (RG4).
Developer tests whose outcome already differs between Patch 1 and Patch 2 are recorded in
`developer_differences.csv`; executing all developer tests exposes incorrect patches that the benchmark tests accept
(Wang et al., 2026). These tests remain in the repository, where the generator can find and run them like any other
developer test, but the generator is not told which of them differ. Stage 3 also records which benchmark tests already
exist at the base commit: PASS_TO_PASS tests belong to the developer suite, and some FAIL_TO_PASS tests exist in their
version before the fix. Together with the trajectories and the generated tests, these records allow the analysis to
measure whether the generator finds, runs and reuses the developer tests that already distinguish the patches.

PatchDiff collects its traces with the test patch applied. PatchDiffTest excludes it, so that the generator works with
the information that the agents had when they wrote their patches: the repository at the base commit, including its
developer tests, but not the tests that the benchmark adds afterwards. The exclusion has two further consequences.
First, the benchmark tests define the positive controls; if the generator could see them, it could copy their inputs
and assertions, and the measured sensitivity would overstate what the method finds without them. Second, an assessment
that reuses the tests used during construction cannot reveal behaviour those tests do not cover; Smith et al. (2015)
evaluate patches with independent tests for this reason. The cost of this choice is that the issue-specific tests,
which are often the most relevant examples, are not available to the generator.

### 5.4 Stage 4: Generate

![Figure 6: Stage 4](figures/F6_generate.png)

*Figure 6. Stage 4 runs the LLM agent once per pair.*

![Figure 8: Generation container](figures/F8_generation_container.png)

*Figure 8. The container in which the agent generates tests for one pair, and the information withheld from it.*

The agent is mini-SWE-agent, a minimal agent in the tradition of SWE-agent
([Yang et al., 2024](https://doi.org/10.52202/079017-1601)), with `openai/gpt-6.1-sol` as the model. It works in a
container that holds the base commit in `/testbed`, copies of the repository with Patch 1 and Patch 2 applied in
`/patch1` and `/patch2`, a working directory `/work`, and the `difftest` command. `difftest` runs a test file with the
pytest part of the first command in the task's `test_cmds` that runs tests, after the task's `rebuild_cmds`, in fresh copies of the base commit, Patch 1
and Patch 2, and reports each test's outcome under the three versions together with warnings for the validity rules
V1–V3. The agent can apply `difftest` to its own tests and to the repository's developer tests. Yang et al. (2024) show that the
interface between an agent and its environment affects agent performance; `difftest` provides the one operation the
task requires. The agent can run its tests, inspect the outcomes and revise the tests until it submits or reports that
it found no difference (Section 7). This execution-driven iteration follows the evidence that execution feedback is a
main contributor to effective LLM-based differential test generation (Etemadi et al., 2025).

Three safeguards protect the environment. The agent is told not to modify `/testbed`, `/patch1` and `/patch2`, and
`difftest` does not rely on them: before every run it restores the repository's files and takes the patched files from
copies kept outside these folders, so that a test cannot differ because the agent edited the code. The git history of
the repository is reduced to the base commit, so that later commits, which may contain the developer's fix, cannot be
inspected. Stage 5 repeats every run in a new container built from the patches of stage 1.

Showing the V1–V3 warnings during generation lets the agent repair invalid tests before it submits them; as a
consequence, a flag at validation indicates that the agent kept a test despite a warning, not that it was unaware of
the rule.

The agent is not given the issue text, the test patch, the FAIL_TO_PASS and PASS_TO_PASS lists, which developer tests
differ between the patches, which patch is gold, or which patch passes. Issue-based test generation reproduces the
behaviour described in the issue (Kang et al., 2023; Mündler et al., 2024), which the benchmark tests already check; differential testing searches for any behaviour in
which the two patches differ. Withholding the issue also keeps PatchDiffTest consistent with PatchDiff, which does not
use the issue for test generation.

### 5.5 Stage 5: Validate

![Figure 7: Stage 5](figures/F7_validate.png)

*Figure 7. Stage 5 re-executes the generated tests in a new container and assigns each pair a result.*

Each submitted test file is executed in a new container, separate from the generation container, ten times under the
base commit, ten times under Patch 1 and ten times under Patch 2; every run is a separate test process, and the
repository's files are restored before it. The repetition addresses flaky tests, whose outcome changes without a change in the code;
rerunning is the most common practice against them ([Luo et al., 2014](https://doi.org/10.1145/2635868.2635920)), and
differential tests in particular can produce flaky outcomes (Gulzar et al., 2019). A test counts as differing only if
it is stable under both patches.

The run on the base commit records, for each differing test, which patch changes the original behaviour. In regression
testing the previous version is the oracle for behaviour that a change is not meant to alter (Barr et al., 2015), and
both DiffTGen and PATCH-SIM compare a patched program with the program before patching (Xin & Reiss, 2017; Xiong et
al., 2018). A difference in which one patch preserves the base behaviour and the other does not is, for example,
consistent with a regression or with deleted functionality (Qi et al., 2015).

Each differing test is checked against the validity rules V1–V3 and receives the marks that apply. One additional,
traced run under each patch records the targets every test reaches; it is kept apart from the ten runs, because the
trace decorators wrap the target functions. Every test is also compared with the developer test functions of the
repository: the most similar one is recorded with its similarity, the ratio of `difflib.SequenceMatcher` over the two
functions' tokens, as in the patch comparison of the sampling, and a test with a similarity of at least 0.8 counts as
reused. Unlike PatchDiff, PatchDiffTest
does not discard tests whose directly invoked function is not a target; it records target coverage per pair (RG4).
Finally, each pair receives one result according to Figure 9.

## 6. Artifacts

Each run of the experiment writes its artifacts to a folder of its own, `runs/<sample set>/<run>/`. The sample set is
named by its number of tasks and a hash of their identifiers, and its runs are numbered `run_1`, `run_2`, and so on;
repeated runs on the same set use the same tasks, patches and settings and differ only in the generator's output. A run
folder holds a copy of the configuration and of the task list, `samples.csv`, `run.json` and `timing.csv` beside the
artifacts of the five stages. Stage 3 involves no LLM and depends only on the tasks, the patches and the settings; a run
whose stage-3 inputs match those of an earlier run of the set may take over that run's stage-3 artifacts instead of
executing the stage again, and records that it did.

| Artifact | Columns or content | Written by | Read by |
|---|---|---|---|
| `samples.csv` | instance_id, repo, base_commit, numbers of FAIL_TO_PASS and PASS_TO_PASS tests, the sampling table's columns | new run | – |
| `run.json` | set, run, date, commit, model, fingerprint of the stage-3 inputs, reused stage 3, every invocation of every stage (start, end, seconds, workers, jobs, errors) | new run, 1–5 | – |
| `timing.csv` | stage, instance_id, item, start, end, seconds, status; for stage 4 api_calls, prompt_tokens, cached_tokens, completion_tokens, reasoning_tokens, cost | 3–5 | – |
| `patches/<instance_id>/<patch>.diff` | gold, mini and ami patch | 1 | 2–5 |
| `pairs.csv` | instance_id, pair, patch_1, patch_2 | 1 | 2–5 |
| `static_pairs.csv` | instance_id, pair, identical | 2 | 3 |
| `changed_functions.csv` | instance_id, patch, file, function, change | 2 | 3 |
| `benchmark/<instance_id>/<patch>.json` | result of the benchmark run of one patch | 3 | 3 |
| `benchmark.csv` | instance_id, patch, passed, failed_tests, excluded_tests | 3 | – |
| `roles.csv` | instance_id, pair, role, outcome_class | 3 | 5 |
| `targets.csv` | instance_id, pair, rank, file, function, patch, trace_length, reached_by_developer_tests, reaches | 3 | 4, 5 |
| `devsuite/<instance_id>/<version>/` | outcomes, details, traces and meta.json (tests, seconds, interrupted, killed) of the developer suite under base, gold, mini and ami | 3 | 3 |
| `devsuite/<instance_id>/<pair>/context.json` | test folder, example tests and their shortest traces per target | 3 | 4 |
| `developer_differences.csv` | instance_id, pair, test, outcome_base, outcome_patch_1, outcome_patch_2 | 3 | – |
| `benchmark_tests.csv` | instance_id, test, list (FAIL_TO_PASS or PASS_TO_PASS), exists_at_base | 3 | – |
| `generation/<instance_id>/<pair>/` | prompt.txt, analysis.md, test_diff.py, target_report.json, trajectory.json | 4 | 5 |
| `runs.csv` | instance_id, pair, verdict, exit_status, steps, cost, seconds, prompt_tokens, cached_tokens, completion_tokens, reasoning_tokens, prompt_version, model, decoding | 4 | – |
| `tests.csv` | instance_id, pair, test, outcomes per version, stable, differs, flags (V1–V3), marks, similar_developer_test, similarity | 5 | – |
| `coverage.csv` | instance_id, pair, target, reached | 5 | – |
| `pair_results.csv` | instance_id, pair, role, result, reason | 5 | – |

## 7. Prompt

The prompt is adapted from PatchDiff (Wang et al., 2026) and kept as a versioned template. PatchDiff's prompt serves
one target per request, always shows the developer's patch as Patch 1, and has no execution; PatchDiffTest serves all targets of a
pair in one agent run, presents two unlabelled patches, and lets the agent execute its tests. The template keeps
PatchDiff's core instruction, to compare the two patches and reason about how the changed functions affect each target
before writing tests, and most of its context: the targets, both patches, and example developer tests with their
shortest call traces (a trace that is the same under both patches, apart from line numbers, is shown once). PatchDiff's extracted contextual code is not needed, because the agent can read the repository.
The template adds the following instructions.

- **Analysis first.** Before writing any test, the agent writes `/work/analysis.md`, stating where the two patches
  differ in behaviour and which inputs should reveal each difference. Directing an LLM to the nuances between two
  versions of a program substantially increases its success in finding failure-inducing tests (Li et al., 2023); the
  file also documents the agent's reasoning for the later analysis.
- **All targets, 1 to 3 tests each.** The agent writes one to three tests per target, each checking a different
  behaviour or class of input, and does not repeat a difference another test already shows. More than one test per
  target makes the agent look beyond the first difference it finds; the condition keeps the extra tests from repeating
  it. The prompt names, for each target, the changed function it reaches, so that targets leading to the same code are
  visible.
- **Assertions from observed behaviour.** Neither patch is to be treated as correct. An assertion states the value or
  exception that the agent observed under one of the patches with `difftest`, never a value it expects without
  executing the code. This mirrors PatchDiff's repair step, which aligns assertions with the output of one patch,
  without making either patch the reference.
- **Legitimate inputs.** Inputs must be permitted by the function's signature and docstring, the developer tests or
  the project's documentation (Section 4).
- **Validity rules.** V1–V3 are stated with one permitted and one forbidden example each.
- **Deterministic tests.** Tests must not depend on time, randomness, the network, the ordering of sets or
  dictionaries, or state shared with other tests; asynchronous waits, concurrency and test-order dependency are among
  the main causes of flaky tests (Luo et al., 2014).
- **Small, documented tests.** Each test checks one behaviour, carries the target in its name, and has a one-line
  docstring stating the difference it checks.
- **Container and `difftest`.** The folders of Figure 8 and the use of `difftest`.
- **Two ways to finish.** The agent either submits `/work/test_diff.py` or reports `NO_DIFFERENCE_FOUND`. In both
  cases it writes `/work/target_report.json`, which names for each target the tests that cover it or the reason no
  difference was found.

The prompt version is recorded with every run.

## 8. Settings

| Setting | Value |
|---|---|
| Tasks and pairs | 30 SWE-bench-Live lite tasks, 90 pairs |
| Agent and model | mini-SWE-agent, `openai/gpt-6.1-sol` |
| Agent limits per pair | 150 steps, $0.50, 1 hour |
| Targets per pair | at most 10, at most 3 entry points per changed function |
| Gold failures above which a benchmark run is repeated | 5 |
| Tests per target | 1 to 3 |
| Generation runs per pair | 1 per run; the experiment is repeated in separate runs on the same tasks and settings |
| Validation runs | 10 per version (base, Patch 1, Patch 2) |
| Docker resources | 4 CPUs and 16 GB per container; at most 2 containers of one task at a time |
| Time limits in stage 3 | 4 hours per benchmark or developer-suite run, 30 minutes per developer test |
| Decoding | the model's default settings, recorded as applied by the API |
| Reuse threshold | similarity ≥ 0.8 to a developer test |
| Seed | 0 (Patch 1 / Patch 2 order) |

## 9. Threats to Validity

**Internal validity.**
- *One generation run per pair.* LLM output varies between runs, so a single run may miss a difference that another
  run would find; repeated runs of the experiment on the same tasks and settings (Section 6) estimate this variation.
- *Model dependence.* The detection rate of LLM-based differential testing depends on the model (Wang et al., 2026).
  The generator model is a setting of the module and is recorded with every run.
- *Flakiness.* Ten runs per version may miss tests that fail only rarely; PatchDiff uses 20.
- *Validity warnings during generation.* Because `difftest` shows V1–V3 warnings, the share of flagged tests measures
  how often the agent kept a test despite a warning, not how often an unguided generator writes invalid tests.
- *Static validity rules.* Rules V1–V3 and the marks are heuristics; they capture recurring
  patterns of invalid or minor differences, but neither every invalid test nor the legitimacy of inputs, and their
  precision is assessed manually.
- *Benchmark run.* The pass/fail of a patch is computed once and may itself be affected by flaky benchmark tests.

**Construct validity.**
- *A valid difference is not a defect.* It shows that two patches behave differently, not which of them is correct;
  PatchDiff could not decide the correctness of 66.2% of the analysed patches with differentiating tests (Wang et al.,
  2026).
- *Targets depend on the developer tests.* A changed function that no developer test reaches is targeted directly,
  without an example of how it is called.
- *Exclusion of the test patch.* It matches the information the agents had and protects the positive controls, but
  withholds the most relevant examples, which may lower sensitivity compared with PatchDiff.
- *Developer tests that already differ.* They are available to the generator, so a difference it reports may be one
  that the developer suite already reveals; reuse is recorded so that such differences can be separated in the
  analysis.

**External validity.**
- *Scope.* The study covers 30 Python tasks from SWE-bench-Live lite and two agents; results may differ for other
  languages, benchmarks and agents.

## References

- Aleithan, R., Xue, H., Mohajer, M. M., Nnorom, E., Uddin, G., & Wang, S. (2024). SWE-Bench+: Enhanced coding
  benchmark for LLMs. arXiv:2410.06992. https://arxiv.org/abs/2410.06992
- Barr, E. T., Harman, M., McMinn, P., Shahbaz, M., & Yoo, S. (2015). The oracle problem in software testing: A survey.
  *IEEE Transactions on Software Engineering*, 41(5), 507–525. https://doi.org/10.1109/TSE.2014.2372785
- Etemadi, K., Mohammadi, B., Su, Z., & Monperrus, M. (2025). Mokav: Execution-driven differential testing with LLMs.
  *Journal of Systems and Software*, 230, 112571. https://doi.org/10.1016/j.jss.2025.112571
- Gulzar, M. A., Zhu, Y., & Han, X. (2019). Perception and practices of differential testing. *ICSE-SEIP 2019*, 71–80.
  https://doi.org/10.1109/icse-seip.2019.00016
- Jimenez, C. E., Yang, J., Wettig, A., Yao, S., Pei, K., Press, O., & Narasimhan, K. (2024). SWE-bench: Can language
  models resolve real-world GitHub issues? *ICLR 2024*. https://arxiv.org/abs/2310.06770
- Kang, S., Yoon, J., & Yoo, S. (2023). Large language models are few-shot testers: Exploring LLM-based general bug
  reproduction. *ICSE 2023*. https://doi.org/10.1109/ICSE48619.2023.00194
- Li, T.-O., Zong, W., Wang, Y., Tian, H., Wang, Y., Cheung, S.-C., & Kramer, J. (2023). Nuances are the key: Unlocking
  ChatGPT to find failure-inducing tests with differential prompting. *ASE 2023*, 14–26.
  https://doi.org/10.1109/ASE56229.2023.00089
- Luo, Q., Hariri, F., Eloussi, L., & Marinov, D. (2014). An empirical analysis of flaky tests. *FSE 2014*, 643–653.
  https://doi.org/10.1145/2635868.2635920
- Lukasczyk, S., & Fraser, G. (2022). Pynguin: Automated unit test generation for Python. *ICSE 2022 Companion*.
  https://doi.org/10.1145/3510454.3516829
- Martinez, M., Durieux, T., Sommerard, R., Xuan, J., & Monperrus, M. (2017). Automatic repair of real bugs in Java: A
  large-scale experiment on the Defects4J dataset. *Empirical Software Engineering*, 22, 1936–1964.
  https://doi.org/10.1007/s10664-016-9470-4
- Mündler, N., Müller, M. N., He, J., & Vechev, M. (2024). SWT-Bench: Testing and validating real-world bug-fixes with
  code agents. *NeurIPS 2024*. https://arxiv.org/abs/2406.12952
- Pizzorno, J. A., & Berger, E. D. (2025). CoverUp: Effective high coverage test generation for Python. *Proceedings of
  the ACM on Software Engineering*, 2(FSE), 2897–2919. https://doi.org/10.1145/3729398
- Qi, Z., Long, F., Achour, S., & Rinard, M. (2015). An analysis of patch plausibility and correctness for
  generate-and-validate patch generation systems. *ISSTA 2015*, 24–36. https://doi.org/10.1145/2771783.2771791
- Rao, N., Gilbert, E., Green, H., Ramananandro, T., Swamy, N., Le Goues, C., & Fakhoury, S. (2025). DiffSpec:
  Differential testing with LLMs using natural language specifications and code artifacts. arXiv:2410.04249.
  https://arxiv.org/abs/2410.04249
- Roy, C. K., Cordy, J. R., & Koschke, R. (2009). Comparison and evaluation of code clone detection techniques and
  tools: A qualitative approach. *Science of Computer Programming*, 74(7), 470–495.
  https://doi.org/10.1016/j.scico.2009.02.007
- Smith, E. K., Barr, E. T., Le Goues, C., & Brun, Y. (2015). Is the cure worse than the disease? Overfitting in
  automated program repair. *ESEC/FSE 2015*, 532–543. https://doi.org/10.1145/2786805.2786825
- Spadini, D., Aniche, M., Bruntink, M., & Bacchelli, A. (2017). To mock or not to mock? An empirical study on mocking
  practices. *MSR 2017*, 402–412. https://doi.org/10.1109/MSR.2017.61
- Wang, Y., Pradel, M., & Liu, Z. (2026). Are "solved issues" in SWE-bench really solved correctly? An empirical study.
  *ICSE 2026*. https://doi.org/10.1145/3744916.3764576
- Xin, Q., & Reiss, S. P. (2017). Identifying test-suite-overfitted patches through test case generation. *ISSTA 2017*,
  226–236. https://doi.org/10.1145/3092703.3092718
- Xiong, Y., Liu, X., Zeng, M., Zhang, L., & Huang, G. (2018). Identifying patch correctness in test-based program
  repair. *ICSE 2018*, 789–799. https://doi.org/10.1145/3180155.3180182
- Yang, J., Jimenez, C. E., Wettig, A., Lieret, K., Yao, S., Narasimhan, K., & Press, O. (2024). SWE-agent:
  Agent-computer interfaces enable automated software engineering. *NeurIPS 2024*.
  https://doi.org/10.52202/079017-1601
- Yu, B., Zhu, Y., He, P., & Kang, D. (2025). UTBoost: Rigorous evaluation of coding agents on SWE-Bench. *ACL 2025*,
  3762–3774. https://doi.org/10.18653/v1/2025.acl-long.189
- Zhang, L., He, S., Zhang, C., Kang, Y., Li, B., et al. (2025). SWE-bench goes live! *NeurIPS 2025*, 163347–163372.
  https://doi.org/10.52202/085713-4923

Figures are drawn by [`make_figures.py`](make_figures.py).
