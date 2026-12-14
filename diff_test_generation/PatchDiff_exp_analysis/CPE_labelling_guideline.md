# CPE labelling guideline

Dec 14, 2026 · Rambod Ghandiparsi

Companion to [CPE_framework.md](CPE_framework.md) (Contextual Patch Equivalence). Labels for PatchDiff\_exp are in [CPE_labels_PatchDiff_exp.xlsx](CPE_labels_PatchDiff_exp.xlsx).

This guideline assigns each pair of patches for the same task one CPE level, L0 to L4 or U, plus tags for evidence, direction, reach and defect type. Follow the steps in order and stop at the first level whose condition holds. It is written for the PatchDiff\_exp data (9 tasks, 40 pair runs) but applies to any two patches on the same base commit.

## Definitions

| Term | Meaning |
| --- | --- |
| Pair | Two patches P1 and P2 for one task, each applied alone to the same base commit. In PatchDiff\_exp, P1 and P2 are `patch_1` and `patch_2` in runs.csv. |
| Hunk | One contiguous changed region of a patch. Changes to test files, docs and changelogs are ignored. |
| Target function (T) | The function the differential tests call directly, given in the `target` column of runs.csv. All local comparisons are made at T. |
| Observable behaviour | Return values, raised exception types, changes to arguments, object state or globals, files written, and stdout or stderr content that callers rely on. |
| Minor difference | Exception message wording, log lines, warnings, timing and performance. Record these in the rationale; on their own they never raise the level above L1. |
| D\_all | Every input T can receive. |
| D\_valid | Inputs allowed by T's contract: type hints, docstrings, the project docs, and checks the base code already makes. When these say nothing, an input is valid if existing callers or tests in the repository pass inputs of that kind. |
| Validated test | A differential test that passes every validation check (see the test validation checklist). Only validated tests count as evidence of a difference. |
| Public entry point | A function, class, method or command that users are meant to call: documented, exported from the package, or named without a leading underscore. |

## Before you label

Gather these for each pair before answering any question. Labelling from the diff alone leads to L1 calls that later turn out wrong.

1. **Both patches**, source files only, and the base commit.
2. **The target function** T and its current code at the base commit.
3. **The generated test file** (`work/test_diff.py`) and its outcomes under each patch (`validation.json`, `validation.txt`).
4. **The generator's verdict and reason** from runs.csv. Treat them as a hint only: the generator does not see the issue.
5. **The issue text** and any linked discussion for the task.
6. **T's contract**: docstring, type hints, the relevant docs page.
7. **The callers of T**: a search for its name across the repository, plus the public entry points that lead to it.
8. **SWE-bench-Live results** for each patch: resolved or not. Look at them only after labelling, so they do not bias the level.

## Procedure

Answer six questions in order and stop at the first exit. The early questions need only code and tests; the issue text is needed from Q5.

```mermaid
flowchart TD
    Q1{"Q1 Identical after normalising layout and comments?"} -->|yes| L0["L0 Identical"]
    Q1 -->|no| Q2{"Q2 Does a validated test or a concrete input show that T differs?"}
    Q2 -->|no| L1["L1 Locally equivalent"]
    Q2 -->|yes| Q3{"Q3 Can a caller or public entry point pass that input?"}
    Q3 -->|no| L2["L2 Globally equivalent"]
    Q3 -->|yes| Q4{"Q4 Is the input inside T's contract?"}
    Q4 -->|no| L3a["L3a Different only on off-contract input"]
    Q4 -->|yes| Q5{"Q5 Do the issue, docs or tests say which behaviour is wanted?"}
    Q5 -->|no| U["U Undecided"]
    Q5 -->|yes| Q6{"Q6 Do both patches meet the issue and the contract?"}
    Q6 -->|yes| L3bc["L3b benign extra / L3c alternative design"]
    Q6 -->|no| L4["L4 Different in context"]
```

1. **Q1 Identical?** Normalise both patches (strip comments, blank lines, formatting) and compare. Same code: label **L0** and stop.
2. **Run the test validation checklist** on every differing generated test before Q2.
3. **Q2 Does T differ?** Answer yes if any validated test differs, or if you find by reading the code a concrete input where T behaves differently. Otherwise label **L1** and stop. Write the input you found in the record.
4. **Q3 Reachable?** Search for every caller of T and every public entry point that leads to it. If none can pass the differing input, label **L2**, write the caller trace and stop.
5. **Q4 Valid input?** Check the differing input against T's contract (D\_valid). If every validated difference uses invalid input, label **L3a** and stop.
6. **Q5 Specified?** Read the issue, the docs and the existing tests. If none of them says which of the two behaviours is wanted, label **U**, describe both behaviours and stop.
7. **Q6 Both acceptable?** If both patches meet the issue and the contract, label **L3b** (one adds a harmless extra) or **L3c** (two reasonable designs). If at least one does not, label **L4**.
8. **Tag** evidence for every pair; direction for L3, L4 and U; reach for L2 to L4; defect type for L4.
9. **Write the rationale**: why this level and not the one below it.

## Level rules

### L0 Identical

- **Assign when** the source changes are the same after removing comments, blank lines, trailing whitespace and formatting differences (an AST comparison is the safest check).
- **Do not assign when** anything else differs, including a renamed local variable, reordered statements or a different string literal. These go to L1 at the earliest.
- **Evidence** is always E0.

### L1 Locally equivalent

- **Assign when** T produces the same observable behaviour under both patches for every input in D\_all, and no validated test shows a difference.
- **Do not assign when** any validated test differs, or code reading finds an input where T behaves differently, even an invalid input. Those go to L2 or L3a.
- **Typical signs:** a redundant `else` after `return`, renamed locals, an equivalent condition written another way, a helper extracted or inlined, the same check placed in a different but always-executed spot.
- **Evidence:** at least E1. A "same" verdict from the generator alone is not enough.

### L2 Globally equivalent

- **Assign when** T behaves differently on some input, but no caller in the repository and no public entry point can produce that input. The program as a whole behaves the same.
- **Do not assign when** a public entry point can pass the input, even if it is unusual or invalid. That is L3a or higher.
- **Typical signs:** the differing input is filtered out earlier by every caller; T is private and every caller passes a fixed type or range.
- **Evidence:** E1 with a written caller trace in the rationale (which callers, and why none reaches the input).

### L3 Different, acceptable in context

Assign L3 when a user can observe the difference through a public entry point, but both patches satisfy the issue and T's contract. Always add one sub-tag:

| Sub-tag | Assign when | Example sign |
| --- | --- | --- |
| L3a precondition | The patches differ only on inputs outside D\_valid | One patch raises `TypeError` on `None`, the other returns an empty result, and the docs say `None` is not allowed |
| L3b benign extra | One patch also handles a case or changes behaviour beyond the issue, and that extra is harmless or helpful | Extra input validation; an additional supported format |
| L3c alternative design | The patches fix the issue in different ways that are both reasonable, with visible differences | Different return type that both satisfy the docs; eager vs lazy evaluation with the same results |

- **Do not assign when** either patch breaks a documented behaviour, an existing test, or a requirement stated in the issue. That is L4.

### L4 Different in context

- **Assign when** at least one patch fails the issue or the contract on a valid input where the other does not, or both fail in different ways.
- **Always tag** direction, reach and defect type.
- **Do not assign when** the only failing inputs are outside D\_valid (L3a) or the issue does not say which behaviour is wanted (U).

### U Undecided

- **Assign when** the difference is observable on valid input, and neither the issue, the docs nor the project's tests say which behaviour is wanted.
- **Do not use** U to avoid a hard judgment. If a reasonable maintainer would clearly prefer one behaviour, decide.
- **Record** both behaviours in one sentence each, so the pair can be revisited.

## Tags

### Evidence (every pair; list all that apply)

| Code | Meaning | Enough on its own for |
| --- | --- | --- |
| E0 | Diff or AST comparison | L0 |
| E1 | Code reading by the rater, written up in the rationale | L1, L2, L3, L4 |
| E2 | Validated differential tests | showing a difference; not for proving L1 |
| E3 | The project's own test suite run under both patches | showing a difference or a regression |
| E4 | An LLM's judgment of equivalence | nothing; supporting only |
| E5 | A formal or symbolic equivalence check | L1, L2 |

### Direction (L3, L4 and U)

| Value | Use when |
| --- | --- |
| P1 better | P1 meets the issue and contract where P2 does not, or meets them more completely |
| P2 better | The reverse |
| Both acceptable | Default for L3 |
| Both wrong | Each patch fails the issue or contract in its own way |
| Undecided | Default for U |

Never assume the gold patch is the better one. Judge both against the issue and the contract.

### Reach (L2, L3 and L4)

Trace the differing input outward from T and record the furthest point at which the difference is still observable.

| Value | The difference is observable at |
| --- | --- |
| Target function | T only; callers absorb it |
| Module | Other functions in T's module or package, but not through a public entry point |
| Public API | A documented function, class or command |
| User-visible | The end result a user sees: output, files, an error shown, a wrong number |

### Defect type (L4 only, for the worse patch)

| Value | Use when |
| --- | --- |
| Regressive | Breaks behaviour that worked at the base commit |
| Partial fix | Fixes some of the issue's cases but not all |
| Irrelevant change | Changes behaviour the issue did not ask about, in a harmful way |
| Erroneous | The intended change itself is implemented wrongly |

## Test validation checklist

A differential test counts as evidence only if it passes all five checks. Record the number of validated differing tests per pair.

- [ ] **Stable.** Rerun it 5 times under each patch. It must pass every time under one patch and fail every time under the other. A test that flips is flaky: drop it.
- [ ] **Fails for the right reason.** The failure is an assertion about T's behaviour, not an import error, a fixture problem, a timeout of the test harness or a missing dependency.
- [ ] **Calls T directly.** The difference must come from T, not from a helper the test calls first. A test that only reaches T through another changed function is tagged as module reach, not local.
- [ ] **Valid input.** The input is in D\_valid. If it is not, keep the test but note it: a pair whose only validated differences are invalid inputs goes to L3a.
- [ ] **Base-commit run.** Run the test on the unpatched base too. Record which patch matches the base: a patch that matches the base on a behaviour the issue asked to change has not fixed it, and a patch that departs from the base on a behaviour the issue did not mention may be regressive.

The generated test encodes what its author thought was correct, without seeing the issue. Read a test's outcome as "these patches differ here", never as "the failing patch is wrong".

## Edge cases and tie-break rules

1. **Several hunks.** Label each hunk, then give the pair the highest level among them. Ignore test and documentation hunks.
2. **Patches edit different functions.** Compare at T. If T is unchanged in one patch, the comparison still holds: T's behaviour is what matters.
3. **Unsure between two levels.** Pick the higher one and say why in the rationale. Underclaiming a difference hides it; a reviewer can lower it.
4. **Unsure between L4 and U.** Choose L4 only if you can point to a sentence in the issue, the docs or an existing test that one patch violates. Otherwise choose U.
5. **Both patches wrong in the same way.** That is L1 or L2 between them. Record the shared defect in the rationale; it is a fact about the task, not the pair.
6. **Only minor differences** (messages, logging, warnings). Assign L1 and list them in the rationale.
7. **Performance differences.** Ignore unless the issue is about performance; then treat performance as observable behaviour.
8. **Generator said "same" but you see a difference.** Your reading wins. Write a test or a concrete input that shows it, and label as usual.
9. **Generator said "differs" but no test survives validation.** Continue as if no test differed, and add a note.
10. **Gold patch looks worse.** Label it as you see it. Direction can favour the agent patch over gold.

## Record format

One row per pair. Fields marked "if" are left empty when they do not apply.

| Field | Allowed values | Notes |
| --- | --- | --- |
| task | instance id | from runs.csv |
| pair | e.g. gold×tianxi | from runs.csv |
| P1, P2 | gold, ami, tianxi, mini | `patch_1`, `patch_2` |
| target | function path | from runs.csv |
| hunks | file : function : level, one per hunk | test and doc hunks left out |
| level | L0, L1, L2, L3, L4, U | highest over hunks |
| L3 sub-tag (if L3) | a, b, c |  |
| evidence | E0 to E5, comma-separated |  |
| validated differing tests | integer | after the checklist |
| direction (if L3, L4, U) | P1 better, P2 better, both acceptable, both wrong, undecided |  |
| reach (if L2 to L4) | target function, module, public API, user-visible |  |
| defect type (if L4) | regressive, partial fix, irrelevant change, erroneous | for the worse patch |
| showing input | one line | the concrete input or call that shows the difference |
| rationale | 2 to 4 sentences | why this level and not the next one down |
| rater | initials |  |
| second rater, agreed | initials, yes or no | subset only |
| resolved P1, resolved P2 | yes, no | filled after labelling |

## Worked examples

The three pairs below were labelled with this guideline and agreed. Use them as anchors when a new pair looks similar.

### amoffat\_\_sh-744, gold×ami: L1

- **Difference:** one patch keeps an explicit `else` after an unconditional `return` in `RunningCommand.__await__`; the other drops it.
- **Why L1:** both branches run exactly the same statements for every input. The generator's 9 tests pass under both patches.
- **Record:** level L1 · evidence E1, E2 · validated differing tests 0.

### pvlib\_\_pvlib-python-2249, gold×mini: L1

- **Difference:** gold computes the century correction terms `a` and `b` before checking `jd > 2299160`; mini computes them only inside that branch. Both add `b` only after the 1582 calendar switch.
- **Why L1:** computing `a` and `b` has no side effects, so the result is the same for every valid date. A fuzz probe of 1,476 inputs (years -4800 to 5000, every day of October 1582, fractional and numpy years) gave identical results; the only differences were exception messages for invalid years (`None`, a string, an integer beyond float range), where both raise the same exception type. Message wording is a minor difference (edge case 6).
- **Lesson:** this pair was first placed at L3b from the generator's description of eager versus lazy computation. Reading the code and probing inputs showed no observable difference, so the generator's reason is a hint, not evidence ("Before you label", item 4).
- **Record:** level L1 · evidence E1, E2, E3 · validated differing tests 0.

### amoffat\_\_sh-744, gold×tianxi: L4

- **Difference:** when a command is run with `_async=True, _return_cmd=True` and awaited, tianxi (P1) calls `wait()` and raises `ErrorReturnCode`, `SignalException` or `TimeoutException` for a failed command. Gold (P2) returns the command without waiting, so awaiting a failed command looks like success.
- **Tests:** 6 of 9 differ and are stable: non-zero exits 1, 7 and 34, SIGTERM, SIGKILL, and a 0.2 s timeout. All pass under tianxi and fail under gold. Successful and explicitly allowed exit codes behave the same.
- **Why L4:** sh's documented behaviour is that a failed command raises. Gold lets a failure pass silently through `await`, which is a valid, public call. The base commit did raise here, the base suite's test\_async\_exc fails under gold, and upstream restored the check the next day in commit f4ffeed, so the defect is regressive rather than a partial fix.
- **Record:** level L4 · evidence E1, E2 · direction P1 (tianxi) better · reach public API · defect type (gold) regressive · showing input `await sh.Command(sys.executable)('-c', 'import sys; sys.exit(1)', _async=True, _return_cmd=True)`.
- **Note:** the timeout test depends on timing; it stayed stable over 5 reruns, so it counts.

## Quality checks

1. **Transitivity within a task.** L0, L1 and L2 behave like equality. If A–B and B–C are both L0 to L2, then A–C must be too. A violation means a missed difference or a weak test: recheck all three pairs. L3 is not transitive and is not checked this way.
2. **Second rater.** A second person labels at least 10 pairs, including every L3, L4 and U pair if there are fewer. Report Cohen's kappa on the level; discuss each disagreement and record the agreed label. Agreement among developers labelling repair patches has been around 0.69, so aim for at least that.
3. **Rationale test.** Each rationale must say why the pair is not the next level down. A rationale that only describes the patches is incomplete.
4. **Showing input.** Every pair at L2 or above must have a concrete input in the record. No input, no difference.
5. **Blind to resolution.** Fill the SWE-bench-Live resolved columns only after the level is final.
