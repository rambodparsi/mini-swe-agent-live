# Prompt design

This folder holds the prompt that the agent of stage 4 receives for each pair of patches (Design.md, Section 7).

| File | Content |
|---|---|
| [`v1/system.j2`](v1/system.j2), [`v1/instance.j2`](v1/instance.j2) | the templates of version `v1`: the system message and the first user message |
| [`prompt.md`](prompt.md) | the templates as text, with their placeholders and where each value comes from |
| [`example_prompt_tablib_613_gold_mini.md`](example_prompt_tablib_613_gold_mini.md) | the prompt as rendered for one pair |

The prompt is adapted from PatchDiff's prompt (Wang, Pradel & Liu, ICSE 2026), but rebuilt for a different setup.
PatchDiff sends one request per target, always shows the developer's patch as Patch 1, and does not execute anything.
In PatchDiffTest, one agent covers all targets of a pair, the two patches are unlabelled and in random order, and the
agent runs its tests with `difftest`. The user message has an opening paragraph and eight tagged parts, in the order
below.

## 1. System message: role and goal

The agent is a testing assistant whose task is to write a test file that distinguishes two patches: each test passes
with one patch and fails with the other, observing behaviour through the project's public interface. This is
PatchDiff's system prompt, extended from one function per request to one test file per pair, with the public
interface stated first because the validity rules build on it.

## 2. Opening paragraph: neutral framing

*"Neither patch is known to be correct, and they may or may not behave differently."* The agent is then asked to
analyse step by step how each function to be tested relates to the modified functions before it writes tests, which is
PatchDiff's chain-of-thought instruction, kept as it is. The neutral wording is new:

- *may or may not differ* does not push the agent to report a difference at any cost; otherwise the negative controls
  (identical pairs) would measure the pressure of the prompt rather than the method;
- *neither is correct* keeps the agent from treating one patch as the reference.

## 3. `<task>`: four steps

1. **`/work/analysis.md` before any test**: where the two patches differ, and which inputs should reveal each
   difference. Directing an LLM to the nuances between two versions of a program is what makes it find
   failure-inducing tests (Li et al., ASE 2023); the file also records the agent's reasoning for the analysis.
2. **1 to 3 tests per target, revised with `difftest`.** Covering every target serves RG4 (coverage of the changed
   code). More than one test per target makes the agent look beyond the first difference it finds; each test must
   check a different behaviour or class of input, so that the extra tests do not repeat one difference. Iterating with
   execution feedback follows Mokav (Etemadi et al., JSS 2025), which identifies such feedback as the main reason for
   effective LLM-based differential testing.
3. **`/work/target_report.json`**: for each target, the tests that cover it or the reason why no difference was found.
   This makes a report of no difference accountable target by target, and gives a per-target record to compare with
   `coverage.csv`.
4. **Finish** (part 9).

## 4. `<functions_to_test>`: the targets

The targets of stage 3, chosen in rounds over the changed functions: the best entry point to every changed function
that developer tests reach, then changed functions that no developer test reaches, then further entry points (at most
three per changed function). An entry point shows the changed function it reaches, *"(reaches csvkit/cli.py -
parse_column_identifiers)"*, so that the agent sees which targets lead to the same code. Changed functions that no
developer test reaches are marked *"changed by a patch; no developer test reaches it"*, so that the agent knows it has
no example for them and must find out itself how to call them.

## 5. `<patch_1>`, `<patch_2>`: the two patches

In the random order of stage 1, without labels, and with code files only. Test files are left out, because tests that
an agent added to its patch are not developer tests. Documentation files are left out, because they do not change
behaviour and a changelog entry would reveal the developer's patch: 8 of the 30 gold patches of the sample contain one.

## 6. `<developer_tests>`: how the project calls each target

For each target that developer tests reach: the code of one developer test, and the call trace from that test to the
function a patch modifies (for example `test_handlers → Logger::configure → Logger::add → should_colorize`). A trace
that is the same under both patches, apart from line numbers, is shown once. This is PatchDiff's main context; in the
trial on pool tasks it was the most useful part of the prompt, because it shows the fixtures and inputs the project
itself uses, which leads to legitimate inputs, and the trace connects the function to be tested with the code that
changed. The agent is not told which developer tests already differ between the patches; it can find and run them
itself, and whether it does is part of the analysis.

## 7. `<rules>`: what a valid test is

- **Assertions from observed behaviour.** An assertion states what the agent observed under one of the patches,
  never a value it expects without having run the code. Without a correct patch there is no oracle, and the behaviour
  observed under one patch is the only defensible assertion. This mirrors PatchDiff's repair step, which aligns a test
  with the output of one patch, without making either patch the reference.
- **Legitimate inputs**: inputs that the signature, docstring, developer tests or documentation allow. Two patches that
  PatchDiff's manual analysis judged correct had been flagged only by tests whose inputs left the expected behaviour
  undefined.
- **V1–V3, each with one permitted and one forbidden example**: no private state, no replaced project code, no code
  inspection. The examples make the boundaries concrete (replacing `requests.get` is permitted, replacing the project's
  helper is not). The rules rest on Mokav's distinction between functional and execution differences, on Spadini et al.
  (MSR 2017) on mocking, and on PatchDiff's invalid tests. The prompt says that `difftest` warns about them and that
  flagged tests are marked at evaluation.
- **Deterministic tests**: no time, randomness, network, ordering of sets or dictionaries, or state shared with other
  tests; these are among the main causes of flaky tests (Luo et al., FSE 2014) and would make the ten validation runs
  report instability instead of differences.
- **Small, documented tests**: one behaviour, the target in the test name, and a one-line docstring naming the
  difference. This costs the agent little and makes the manual analysis and the second rater's work easier.

## 8. `<environment>`: the container and `difftest`

The folders `/testbed`, `/patch1`, `/patch2` and `/work`, what `difftest` does, and mini-SWE-agent's usual shell
conventions (at least one bash call per response, every command in a new subshell). One warning matters in practice: pytest
started inside `/patch1` would still import the code from `/testbed` (the project is installed in editable mode), so
tests must be run with `difftest`. The agent is also told that it can run the repository's own test files with it.

## 9. `<finishing>`: two exact endings

`echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT && echo TESTS_SUBMITTED`, or the same with `NO_DIFFERENCE_FOUND`, each
after the target report is written. They follow mini-SWE-agent's submission protocol, so that stage 4 reads the verdict
without interpretation. A run that ends in any other way, for example at the step limit, is *unfinished* and becomes
*error* in the pair results.

## Deliberately left out

| Not in the prompt | Why |
|---|---|
| the issue text | it would steer the tests towards the behaviour the benchmark tests already check |
| the test patch, the FAIL_TO_PASS and PASS_TO_PASS lists | they keep the positive controls honest, and the agents did not have them when they wrote their patches |
| which patch is gold, which passes, which developer tests differ | they keep the agent blind to the answer |
| documentation files of the patches | they do not change behaviour and would reveal the gold patch |

## Order, format and versions

The task comes first, so that the agent reads the material knowing what it is for; the patches and the examples
follow, then the rules and the environment, and the finishing instructions come last, closest to where the agent
starts working. Each part has its own tag, so that the material is kept apart from the instructions and the template
can leave out a part that is empty (no `<developer_tests>` when no developer test reaches a target). The templates are
versioned: a change to the prompt goes into a new folder (`v2/`, ...), `config.yaml` selects it with `prompt_version`,
and every run records the version in `runs.csv`.
