# Task content summary

Content of the issue (the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`) for the 10 sampled tasks, including `deepset-ai__haystack-8725`, which was dropped before test generation because all its patches were identical. The same table is in [Task_content_summary.csv](Task_content_summary.csv); each task's full analysis is in its own file, linked in the first column.

## Fields

- **Reproduction / failing test:** whether the issue shows the failure, and how.
  - **test case:** an input together with the exact expected output.
  - **runnable script:** code that shows the bug when run as given.
  - **runnable commands:** shell commands that show the bug.
  - **steps + external setup:** reproduction steps that need something not in the repo.
  - **steps + traceback:** prose steps plus the error output, no code.
  - **prose steps:** a description of what to do, nothing else.
  - **usage snippet:** code that shows the API wanted, not a failure.
  - **none.**
- **Current / expected behaviour:** whether the issue says what happens now and what should happen, quoted where it does.
- **Location hints:** functions, files, commands or APIs that the issue names.
- **Suggested fix:** whether the issue proposes a fix, and how concrete it is.
- **Scope:** whether the issue says which cases are covered, and what it leaves open.

`hints_text` (the issue comments) is a separate field in the dataset and is not part of the problem statement. Where the comments hold something the statement lacks, the task file notes it under "Outside the statement".

## Table

| Task | Issue | PR | Type | Words | Reproduction / failing test | Current behaviour | Expected behaviour | Location hints | Suggested fix | Scope |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [pvlib__pvlib-python-2249](pvlib__pvlib-python-2249.md) | [#2077](https://github.com/pvlib/pvlib-python/issues/2077) | [#2249](https://github.com/pvlib/pvlib-python/pull/2249) | bug | 115 | **test case** (inputs, actual 2026867.8, expected 2026871.8) | yes, exact value | yes, exact value | function | hint (calendar cutoff) | clear |
| [matplotlib__matplotlib-29258](matplotlib__matplotlib-29258.md) | [#29202](https://github.com/matplotlib/matplotlib/issues/29202) | [#29258](https://github.com/matplotlib/matplotlib/pull/29258) | bug | 150 | **runnable script** + screenshot | yes | yes ("bigger font size") | API + method | workaround that implies the fix | clear |
| [pdm-project__pdm-3255](pdm-project__pdm-3255.md) | [#3254](https://github.com/pdm-project/pdm/issues/3254) | [#3255](https://github.com/pdm-project/pdm/pull/3255) | bug | 204 | **runnable commands** + output | yes | yes | none in code | none | clear |
| [conan-io__conan-17183](conan-io__conan-17183.md) | [#17101](https://github.com/conan-io/conan/issues/17101) | [#17183](https://github.com/conan-io/conan/pull/17183) | bug | 653 | steps + external setup (needs Bazel), log | yes, with the two commands | implicit | file, line, function | **full code** | partial: names `clean` only |
| [yt-dlp__yt-dlp-11425](yt-dlp__yt-dlp-11425.md) | [#6564](https://github.com/yt-dlp/yt-dlp/issues/6564) | [#11425](https://github.com/yt-dlp/yt-dlp/pull/11425) | bug | 485 | steps + external setup (user's browser profile), log | yes (warning) | implicit | CLI option only | none | unclear |
| [pybamm-team__pybamm-4644](pybamm-team__pybamm-4644.md) | [#4637](https://github.com/pybamm-team/PyBaMM/issues/4637) | [#4644](https://github.com/pybamm-team/PyBaMM/pull/4644) | bug | 132 | steps + traceback | yes (traceback) | implicit (no error) | function, attribute | weak (title) | partial: `mesh` only |
| [sissbruecker__linkding-989](sissbruecker__linkding-989.md) | [#883](https://github.com/sissbruecker/linkding/issues/883) | [#989](https://github.com/sissbruecker/linkding/pull/989) | bug | 141 | prose steps | yes | yes | feature and folder names | weak (analogy) | partial |
| [amoffat__sh-744](amoffat__sh-744.md) | [#743](https://github.com/amoffat/sh/issues/743) | [#744](https://github.com/amoffat/sh/pull/744) | feature | 142 | usage snippet | yes | yes | method, kwarg | two options | open |
| [wireservice__csvkit-1274](wireservice__csvkit-1274.md) | [#1267](https://github.com/wireservice/csvkit/issues/1267) | [#1274](https://github.com/wireservice/csvkit/pull/1274) | feature | 95 | none (a workaround command) | external (Excel) | yes | tool name | yes (prepend BOM bytes) | ambiguous |
| [deepset-ai__haystack-8725](deepset-ai__haystack-8725.md) | [#8653](https://github.com/deepset-ai/haystack/issues/8653) | [#8725](https://github.com/deepset-ai/haystack/pull/8725) | feature | 49 | none | yes | yes | class, method | yes (remove) | clear |

The first three are ordered by how close they come to a failing test. Only **pvlib** gives a true test case, an input with an exact expected value, and only **matplotlib** and **pdm** give a reproduction that anyone can run as written. Three bug reports (conan, yt-dlp, pybamm) reproduce only with an outside setup or show only a traceback. linkding gives prose steps alone. The three feature requests have no failing test, as you would expect.

## Observations


1. **A test case in the issue is rare.** Only pvlib gives an input with an exact expected value. matplotlib and pdm give runnable reproductions without an exact oracle. The other seven give nothing that anyone can run as written: three are feature requests, and four are bug reports that need an outside setup or give only steps.
2. **Expected behaviour is often only implied.** It is left implicit in conan, yt-dlp and pybamm, where the expectation is simply "no error" or "should work".
3. **The clearest tasks left the least room for difference.** haystack, with two named items to delete, ended with identical patches. pvlib, with its test case, has only L1 pairs. pdm and matplotlib, both clear, have only L2 or L3a pairs, which differ only on unreachable or off-contract input.
4. **Every L4 task has a gap in the issue at the point where the patches split.** In sh-744, error behaviour on await is unstated. In linkding-989, previews shared by several bookmarks are not covered. In conan-17183, the scope is limited to `clean` although the reporter's own recipe also calls `test()`. In yt-dlp-11425, the 2023 statement does not describe the cause that the 2024 fix handles.
5. **Some key requirements live only in the comments.** For yt-dlp, csvkit and pybamm, the information that decided the merged design is in `hints_text`, not in the problem statement. If the agents saw only the problem statement, they could not have known it.
