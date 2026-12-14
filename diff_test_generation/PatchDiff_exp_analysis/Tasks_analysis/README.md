# Tasks_analysis

There is one file per task in [PatchDiff_exp](../../PatchDiff_exp), named by its SWE-bench-Live instance id. Each file has one table, which holds that task's rows from the *Pair labels* sheet of [CPE_labels_PatchDiff_exp.xlsx](../CPE_labels_PatchDiff_exp.xlsx). Each row is one pair of patches that PatchDiff compared. The pair was labelled with the [CPE labelling guideline](../CPE_labelling_guideline.md), which the [CPE framework](../CPE_framework.md) explains in full.

| File | Pairs |
| --- | --- |
| [amoffat__sh-744.md](amoffat__sh-744.md) | 6 |
| [conan-io__conan-17183.md](conan-io__conan-17183.md) | 4 |
| [matplotlib__matplotlib-29258.md](matplotlib__matplotlib-29258.md) | 3 |
| [pdm-project__pdm-3255.md](pdm-project__pdm-3255.md) | 3 |
| [pvlib__pvlib-python-2249.md](pvlib__pvlib-python-2249.md) | 3 |
| [pybamm-team__pybamm-4644.md](pybamm-team__pybamm-4644.md) | 6 |
| [sissbruecker__linkding-989.md](sissbruecker__linkding-989.md) | 5 |
| [wireservice__csvkit-1274.md](wireservice__csvkit-1274.md) | 5 |
| [yt-dlp__yt-dlp-11425.md](yt-dlp__yt-dlp-11425.md) | 5 |

## Columns

An empty cell means the column does not apply to that row's level. For example, Direction is only filled for L3, L4 and U.

### Which pair

| Column | Meaning |
| --- | --- |
| **Task** | The SWE-bench-Live instance id. |
| **Pair** | The pair's name, from the PatchDiff_exp run folder (for example `gold×ami`). |
| **P1**, **P2** | The two patches, in the order PatchDiff used (`patch_1`, `patch_2` in `runs.csv`). Each one is `gold` (the upstream fix), `ami`, `tianxi` or `mini` (agent patches). **Direction** refers to P1 and P2 in this order. |

### The label

| Column | Meaning |
| --- | --- |
| **CPE level** | The Contextual Patch Equivalence level: the first level whose condition holds. **L0** identical code; **L1** the target function behaves the same on every input; **L2** the target function differs, but no caller or public entry point can reach the difference; **L3** observable difference, but both patches meet the issue and the contract; **L4** one patch fails the issue or the contract where the other does not; **U** undecided, because the issue and docs do not say which behaviour is wanted. |
| **L3 sub-tag** | Only for L3. It says why the difference is acceptable. **a**: the patches differ only on inputs outside the documented contract. **b**: one patch adds a harmless extra. **c**: two reasonable designs. |
| **Direction** | For L3, L4 and U. Which patch is better: `P1 better`, `P2 better`, `both acceptable`, `both wrong` or `undecided`. Gold is not assumed to be correct. |
| **Reach** | For L2 to L4. How far out the difference can still be observed, tracing callers outward from the target function: `target function`, `module`, `public API` or `user-visible`. |
| **Defect type (worse patch)** | For L4 only. What is wrong with the worse patch, using PatchDiff's categories. **regressive**: it breaks behaviour that worked on the base commit. **partial fix**: it fixes only part of the issue. **irrelevant behavioural change**: it changes behaviour the issue did not ask about. **erroneous modification**: it is wrong in another way. |

### The evidence

| Column | Meaning |
| --- | --- |
| **Evidence** | What the label rests on. Every code that applies is listed. **E0** the diff alone; **E1** code reading; **E2** validated differential tests; **E3** the project's own tests or direct probes; **E4** an LLM's equivalence judgment (never enough on its own); **E5** a formal or symbolic check. |
| **Validated differing tests** | How many of PatchDiff's generated tests count as evidence of a difference. A test counts when it passes on one patch and fails on the other, gives the same outcome on all 5 reruns, and fails for the right reason. It must also call the target directly and use valid input. The *Test validation* sheet of the Excel file has every test and the checks applied to it. A summarised test with several variants counts once per variant. A count of `0` beside L4 means that the generated tests missed the difference and the label rests on a probe or on code reading. |
| **Showing input** | A concrete input or call that makes the two patches behave differently, with what each patch does. When there is none, it says `none found` or explains why. |
| **Rationale** | Why the pair gets this level and not the level below it. This includes how the behaviours differ, what the issue and upstream asked for, and which generated tests were counted or left out, and why. |

### Where the difference is

| Column | Meaning |
| --- | --- |
| **Target** | The target function PatchDiff's tests call, as `file - Class::function` (from `runs.csv`). |
| **Hunks** | A level for each changed part of the code, as `file : function : level`, separated by `;`. The pair's CPE level is the highest of these. Hunks that change only tests or docs are left out. |

### Outcome and review

| Column | Meaning |
| --- | --- |
| **Resolved P1**, **Resolved P2** | Whether SWE-bench-Live counts each patch as resolving the task. These were filled in only after labelling, so they could not bias the level. All patches in these 9 tasks are resolved. |
| **Rater** | Who assigned the label. All rows: `Claude` (one LLM rater). |
| **Second rater** | Who checked the label independently. Empty until the review is done. |
| **Agreed** | Whether the two raters agree, or the label they agreed on after discussing it. Empty until the review is done. |
