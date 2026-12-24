# PatchDiffTest prompt, version v1

The prompt that the agent of stage 4 receives for each pair, written out as plain text. Parts in **[square brackets]**
are filled in for each pair; everything else is sent word for word. The prompt comes from the templates
[`v1/system.j2`](v1/system.j2) and [`v1/instance.j2`](v1/instance.j2), which stage 4 fills in (`render` in
[`../patchdifftest/stage4_generate.py`](../patchdifftest/stage4_generate.py)). Why each part is there is explained in
[`README.md`](README.md); the prompt as rendered for one pair is in
[`example_prompt_tablib_613_gold_mini.md`](example_prompt_tablib_613_gold_mini.md).

## What fills the brackets

| Placeholder | Filled with | From |
|---|---|---|
| `[file] - [function]` in `<functions_to_test>` | the targets of the pair, chosen in rounds over the changed functions: the best entry point to each changed function, then changed functions that no developer test reaches (marked as such), then further entry points; at most 3 entry points per changed function and 10 in all. `(reaches ...)` names the changed function an entry point leads to | stage 3 (`targets.csv`, `devsuite/<instance_id>/<pair>/context.json`) |
| `[the code files of Patch 1/2]` | the two patches in the pair's Patch 1 / Patch 2 order, without test and documentation files | stage 1 (`patches/`, `pairs.csv`) |
| sections of `<developer_tests>` | for each target that developer tests reach: one developer test and its shortest call trace to a modified function; one trace when it is the same under both patches apart from line numbers, otherwise one per patch. The whole part is left out when no developer test reaches any target | stage 3 (`context.json`) |
| `[project module]` | the project's first top-level module name followed by `.module` (in the V2 example) | the repository at `base_commit` |
| `[test folder]` | the folder where `difftest` places the test file: the folder whose tests most often reach the changed code | stage 3 (`context.json`) |
| `[pytest command]` | the pytest part of the first command in the task's `test_cmds` that runs tests | dataset field `test_cmds` |

## System message

~~~~text
You are an assistant specializing in software testing. Your task is to write a Python test file that distinguishes two patches of the same repository: each test should pass with one patch and fail with the other. Analyze how the changes made by each patch affect the behavior of the functions to be tested, and test that behavior through the project's public interface.
~~~~

## First user message

~~~~text
Two patches, Patch 1 and Patch 2, change the same repository. Neither patch is known to be correct, and they may or may not behave differently. Based on the code and the patch details below, carefully analyze the two patches step by step to determine whether there is any semantic difference between them. Analyze the relationship between each function to be tested and the functions the patches modify, and how the changes affect the behavior of the function to be tested. Once the relationship and impact are clear, write tests that semantically differentiate between the patches: each test passes with one patch and fails with the other.

<task>
1. Before writing any test, write /work/analysis.md: where the two patches differ in behavior, and for each difference, which inputs to the functions below should reveal it.
2. Write your tests in /work/test_diff.py: 1 to 3 tests for each function to be tested. Each test checks a different behavior or a different class of input; do not repeat a difference that another test already shows. Run them with `difftest` and revise them until they behave as you intend.
3. Write /work/target_report.json, which says for each function to be tested which of your tests cover it, or why you found no difference there:
   {"targets": [{"target": "<file> - <function>", "tests": ["test_name", ...], "reason": "<empty if tests is not empty>"}]}
4. Finish (see "Finishing" below).
</task>

<functions_to_test>
1. [file] - [function]
2. [file] - [function] (reaches [file of the changed function] - [changed function])
3. [file] - [function] (changed by a patch; no developer test reaches it)
...
</functions_to_test>

<patch_1>
[the code files of Patch 1, as a unified diff]
</patch_1>

<patch_2>
[the code files of Patch 2, as a unified diff]
</patch_2>

<developer_tests>
Existing tests of the repository that call the functions to be tested, with the call trace from the test to a function that a patch modifies. Use them to understand how the project sets up and calls these functions.

## 1. [file] - [function]

Example test ([test file] - [test function]):
```python
[code of the developer test]
```

Call trace (the same with both patches, apart from line numbers; shown with Patch 1 applied):
```
File [test file], line [n], in [test function]
    [code line]
File [file], line [n], in [function]
    [code line]
File [file of the modified function], line [n], in [modified function]
```

## 2. [file] - [function]

Example test ([test file] - [test function]):
```python
[code of the developer test]
```

Call trace with Patch 1 applied:
```
[trace]
```

Call trace with Patch 2 applied:
```
[trace]
```

...
</developer_tests>

<rules>
- Neither patch is to be treated as correct. Every assertion states a value or an exception that you observed with `difftest` (or by running the code) under one of the patches; never assert a value you expect without having observed it.
- Use only inputs that the function's signature and docstring, the repository's tests or its documentation allow.
- Observe behavior through the project's public interface:
  - V1, no private state. Do not read, call or assert on private attributes, methods or functions (names with one leading underscore).
    Permitted: `assert config.get("timeout") == 30`. Not permitted: `assert config._values["timeout"] == 30`.
  - V2, no replaced project code. Do not patch, mock or overwrite functions, classes, modules or attributes of the project itself. Replacing external dependencies (network, file system, third-party services) is permitted.
    Permitted: `monkeypatch.setattr("requests.get", fake_get)`. Not permitted: `mock.patch("[project module].helper", return_value=1)`.
  - V3, no code inspection. Do not read or parse the project's source files, and do not inspect its code objects; inspecting a signature is permitted.
    Permitted: `inspect.signature(func)`. Not permitted: `inspect.getsource(func)` or reading the text of a `.py` file.
  `difftest` warns about tests that break these rules; such tests are flagged when the run is evaluated.
- Tests must be deterministic: do not depend on the current time, randomness, the network, the order of sets or dictionaries, or state shared with other tests.
- Keep each test small: it checks one behavior, contains the name of the function it tests in its own name, and has a one-line docstring saying which difference it checks.
</rules>

<environment>
You work in a Linux shell. Each response explains briefly what you are doing and makes at least one bash tool call; every command runs in a new subshell (prefix commands with `cd DIR &&` where needed). Use non-interactive commands only.

- /testbed: the repository before either patch. Do not modify it.
- /patch1, /patch2: the repository with Patch 1 or Patch 2 applied, for reading. Do not modify them.
- /work: your working directory.
- `difftest [FILE]` (default /work/test_diff.py) copies the file into the repository as [test folder]/test_difftest.py (so the repository's conftest files apply), runs it with `[pytest command]` under the base commit, Patch 1 and Patch 2, and shows each test's outcome under the three versions, the exception of each test that did not pass, and validity warnings. Run tests with `difftest`: pytest started in /patch1 or /patch2 imports the code from /testbed, not the patch. You can also run the repository's own test files with `difftest`.
</environment>

<finishing>
When /work/test_diff.py holds tests that pass with one patch and fail with the other, and /work/target_report.json is written, finish with this exact command, as a command of its own:

echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT && echo TESTS_SUBMITTED

If you found no test that passes with one patch and fails with the other, write /work/target_report.json with a reason for each function, then finish with:

echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT && echo NO_DIFFERENCE_FOUND

You cannot continue working after this command.
</finishing>
~~~~
