# Contextual Patch Equivalence (CPE): a framework for differential patch analysis

Dec 14, 2026 · Rambod Ghandiparsi

> **Name.** This framework was first drafted as "patch equivalence levels". It is now called **Contextual Patch Equivalence (CPE)**: each level says how much context (the target function, the whole program, or the issue and the project's contract) is needed before two patches can be told apart. A pair's label is its **CPE level**.


## Summary

Two patches for the same task are placed on one of five CPE levels, from textually identical (L0) to different in a way that matters for the issue (L4). A level is the first one whose condition holds. Levels L0 to L2 are claims about program behaviour and can be checked with diffs, tests and code reading. Levels L3 and L4 are judgments about intent and need the issue, the docs and the project's conventions. Pairs that cannot be judged get the label U (undecided), not a forced level.

Three tags carry what the level alone cannot: the **evidence** behind the claim, the **direction** of a difference (which patch is better, if either), and the **reach** of the difference (target function, module, public API, user-visible).

| Level | Name | Short test |
| --- | --- | --- |
| L0 | Identical | Same code after normalising layout and comments |
| L1 | Locally equivalent | The target function behaves the same on every input |
| L2 | Globally equivalent | The target function differs, but no caller or public entry point can observe it |
| L3 | Different, acceptable in context | The difference is observable, but both patches meet the issue and the project's contract |
| L4 | Different in context | At least one patch fails the issue or the contract where the other does not |
| U | Undecided | Observable difference; the issue and docs do not say which behaviour is wanted |

## Core definitions

Every level is stated against three fixed choices, made once for the whole study so labels do not drift between cases.

**Unit of comparison.** A pair (P1, P2) of patches for one task, both applied to the same base commit. Each hunk is labelled, and the pair takes the highest level among its hunks. The **target function** T is the function the differential tests call, as chosen by PatchDiff from call traces ([Wang 2026](https://doi.org/10.1145/3744916.3764576)). Using T as the unit avoids an undefined comparison when two patches edit different functions.

**Observable behaviour O.** What counts as a difference:

- counts: return values, raised exception types, changes to arguments, object or global state, files and stdout;
- noted as *minor*, not a difference on its own: error-message wording, logging, warnings, timing and performance.

**Input domain.** D\_all is every input T can receive. D\_valid is the subset allowed by T's documented contract: type hints, docstrings, the docs, and checks the base code already makes. The split between D\_all and D\_valid is what separates L2 from L3a (see below).

Behavioural equivalence in general is undecidable, so L1 and L2 are claims supported by evidence, never proofs ([Budd 1982](https://doi.org/10.1007/bf00625279) (not read in full)). The evidence tag records how strong each claim is.

## The levels and their roots

### L0 Identical

Two patches are L0 when their code is the same after layout, whitespace and comments are normalised, which is a Type-1 clone in the clone-detection taxonomy ([Roy 2009](https://doi.org/10.1016/j.scico.2009.02.007) (not read in full)). An AST differ such as GumTree makes the check robust to formatting ([Falleri 2014](https://doi.org/10.1145/2642937.2642982) (not read in full)). PatchDiff skips such pairs before generating tests ([Wang 2026](https://doi.org/10.1145/3744916.3764576)). L0 is not rare for agents: in one SWE-bench study, 6.5–27.1% of resolved agent patches were Type-1 clones of the developer patch, and 43–68% were not clones at all ([Ceka 2026](https://doi.org/10.1145/3832285)). Renamed variables (Type-2) are not L0 here; they go to L1 with code reading as evidence.

### L1 Locally equivalent

L1 holds when T returns the same observable behaviour under both patches for every input in D\_all. This is the classic program-equivalence question, studied as regression verification of two program versions ([Godlin 2009](https://doi.org/10.1145/1629911.1630034) (not read in full)), with tools that compare versions symbolically ([Person 2008](https://doi.org/10.1145/1453101.1453131) (not read in full); [Lahiri 2012](https://doi.org/10.1007/978-3-642-31424-7_54) (not read in full)) and benchmarks of equivalent and non-equivalent program pairs ([Badihi 2021](https://doi.org/10.1109/msr52588.2021.00084) (not read in full)). Mutation testing faces the same wall as the equivalent-mutant problem ([Madeyski 2014](https://doi.org/10.1109/tse.2013.44) (not read in full)).

LLMs are now used to judge equivalence without running code. An agent that traces the code in a structured way reached 88.8% accuracy on curated SWE-bench patch pairs and 93% on real agent patches against gold, but its errors were mostly non-equivalent pairs called equivalent after a missed path ([Ugare 2026](https://arxiv.org/abs/2603.01896)). EquiBench reports similar limits for LLM equivalence reasoning ([Wei 2025](https://doi.org/10.18653/v1/2025.emnlp-main.1718) (not read in full)). An LLM verdict of "equivalent" is therefore weak evidence for L1.

### L2 Globally equivalent

L2 holds when T differs on some inputs, but no caller in the program and no public entry point can pass those inputs, so the program as a whole behaves the same. Programming-language theory calls this contextual or observational equivalence: two pieces of code are equal if no surrounding program can tell them apart. Change impact analysis gives the practical tool: trace from the changed function to the tests and entry points it affects ([Ren 2004](https://doi.org/10.1145/1035292.1029012) (not read in full)). A weaker, test-based version groups patches that produce indistinguishable results on a given test suite ([Mechtaev 2018](https://doi.org/10.1145/3241980)a (not read in full)). Ugare 2026 used exactly this, "equivalent modulo tests", for SWE-bench patch pairs. Record which one you mean: test-equivalence is evidence for L2, not L2 itself.

### L3 Different, acceptable in context

L3 holds when the difference can be observed through the public API, yet both patches satisfy the issue and the project's contract. The literature points to three sources, kept as sub-tags:

- **L3a precondition.** The patches differ only on inputs outside D\_valid. Formally this is conditional equivalence: equal under an input condition ([Hawblitzel 2013](https://doi.org/10.1007/978-3-642-38574-2_20) (not read in full)). PatchDiff's false alarms included tests that used inputs whose behaviour is undefined ([Wang 2026](https://doi.org/10.1145/3744916.3764576)).
- **L3b benign extra.** One patch handles more cases or changes behaviour outside the issue, harmlessly. PatchDiff's "supplementary semantic change" (27.3% of its differences) lands here or in L4, depending on whether the extra is wanted.
- **L3c alternative design.** Two different fixes that both meet the issue. Real implementations of the same function rarely follow exactly the same specification ([Mechtaev 2018](https://doi.org/10.1145/3180155.3180247)b (not read in full)), and the developer patch can itself contain unnecessary changes, which produced half of PatchDiff's false positives.

L3 is a judgment, and judgments disagree. When 35 developers labelled 189 repair patches, pairwise agreement was substantial but not perfect, with Cohen's kappa of 0.691 ([Le 2019](https://doi.org/10.1109/icse.2019.00064)).

### L4 Different in context

L4 holds when at least one patch fails the issue or the contract where the other does not. This is the overfitting problem of test-based repair: a patch passes the tests yet does not fix the bug in general ([Smith 2015](https://doi.org/10.1145/2786805.2786825) (not read in full); [Qi 2015](https://doi.org/10.1145/2771783.2771791) (not read in full)). On SWE-bench, PatchDiff classed the incorrect patches it found as regressive, partial fixes, irrelevant behavioural changes and erroneous modifications ([Wang 2026](https://doi.org/10.1145/3744916.3764576)). UTBoost found 345 patches wrongly counted as passed because the original tests were too narrow ([Yu 2025](https://doi.org/10.18653/v1/2025.acl-long.189) (not read in full)).

### U Undecided

U is a result, not a failure. PatchDiff could not decide 66.2% of its sampled divergent patches, because the issue did not specify the behaviour in question ([Wang 2026](https://doi.org/10.1145/3744916.3764576)). Counting U honestly shows how far the benchmark's issues under-specify the fix.

## Tags

The level is one axis. Four tags record what it cannot, each with a fixed set of values.

| Tag | Applies to | Values |
| --- | --- | --- |
| Evidence | every label | E0 diff only · E1 code reading · E2 validated differential tests · E3 project test suite · E4 LLM equivalence judgment · E5 formal or symbolic check |
| Direction | L3, L4, U | P1 better · P2 better · both acceptable · both wrong · undecided |
| Reach | L2 to L4 | target function · module · public API · user-visible |
| Defect type | L4 | regressive · partial fix · irrelevant behavioural change · erroneous modification (after [Wang 2026](https://doi.org/10.1145/3744916.3764576)) |

**Evidence** is several values at once when several sources agree, for example E1+E2. E2 counts only for tests that passed the validity checks in the threats section. E4 never stands alone for L1 or L2, given the missed-path errors reported for LLM judges ([Ugare 2026](https://arxiv.org/abs/2603.01896)).

**Direction** never assumes the gold patch is right. In amoffat\_\_sh-744, the gold patch is the one that fails the generated tests, and the tests encode a defensible reading of the expected behaviour.

**Reach** answers the question of how far a difference spreads into the software. Rate it by tracing callers from T outward and noting the furthest point at which the difference is still observable.

## Decision procedure

Work down the questions and stop at the first exit. Cheap checks come first: a diff settles L0, and the issue is only needed from the fourth question on.

Each pair stops at the first level whose condition holds (6 questions, 7 outcomes):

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

A "validated" test in the second question is one that survives the reruns and the base-commit run described under threats to validity. When the second question cannot be answered with confidence, label the pair L1 with its evidence tag and revisit it if new tests appear.

## Applying it to PatchDiff\_exp

PatchDiff\_exp holds 40 pair runs over 9 SWE-bench-Live tasks and four patch sources (gold, ami, tianxi, mini). Each run stores the generated test (`work/test_diff.py`), per-test outcomes under both patches (`validation.json`), and the generator's verdict (`runs.csv`: 33 differs, 7 same). PatchDiff's verdict maps onto the levels only partly: "same" is a candidate L0 to L2, and "differs" rules out L0 and L1 only after the differing tests pass the validity checks.

### One record per pair

| Field | Content |
| --- | --- |
| task, pair, P1, P2 | from runs.csv |
| target function | from runs.csv `target` |
| resolved P1, resolved P2 | SWE-bench-Live result per patch |
| hunks | one line per hunk: file, function, level |
| level | L0 to L4 or U, the highest over hunks |
| L3 sub-tag | a, b or c |
| evidence | E0 to E5, several allowed |
| direction, reach, defect type | as in Tags |
| valid differing tests | count after reruns and base run |
| rationale | two or three sentences, with the input that shows the difference |
| rater, second rater | for agreement on a subset |

### First placements, to be confirmed

| Pair | Proposed label | Basis |
| --- | --- | --- |
| amoffat\_\_sh-744 gold×ami | L1, E1 | Only a redundant `else` after an unconditional `return` |
| pvlib\_\_pvlib-python-2249 gold×mini | L3b or L2, E1 | Same Julian days on supported inputs; validation timing differs |
| amoffat\_\_sh-744 gold×tianxi | L4, E2, direction P1 (tianxi) better?, reach public API | Gold does not raise when a failed command is awaited with `_return_cmd=True`; 6 of 9 tests fail on gold |

### Agreement across pairs

L0, L1 and L2 are equivalence relations, so they must be transitive within a task: if A and B are L1 and B and C are L1, then A and C are at most L1. A violation points to a weak test or a wrong label. L3 is not transitive, since two patches can each be acceptable against a third without being acceptable against each other, so it is not checked this way.

## Threats to validity

| Threat | Why it matters | Handling |
| --- | --- | --- |
| Flaky tests | A test that fails by chance fakes a difference ([Luo 2014](https://doi.org/10.1145/2635868.2635920) (not read in full)) | Rerun each differing test 5 times under each patch; PatchDiff used 20 runs and kept only tests that always pass under one patch |
| LLM-written oracles | The test generator decides what is correct, without the issue text | Never read direction from test outcomes; judge it separately from the issue |
| Invalid inputs | A test that calls T outside its contract flags a non-difference | Check each differing input against D\_valid; outside it means L3a |
| Tests are not exhaustive | "No difference found" is not equivalence | L1 and L2 always carry an evidence tag; a single generated file is E2 at most |
| Base behaviour unknown | A difference can be a regression or the fix itself | Also run each test on the unpatched base |
| Gold as truth | Gold can contain unnecessary or even worse changes | Direction allows "P1 better" against gold |
| Rater bias | L3 and L4 are judgments | A second rater on a subset, reporting Cohen's kappa; developers reached 0.691 on repair patches ([Le 2019](https://doi.org/10.1109/icse.2019.00064)) |
| Automated labels | Test-based labelling alone agreed poorly with developers, kappa 0.07 to 0.16 ([Le 2019](https://doi.org/10.1109/icse.2019.00064)) | Use generated tests to find differences, never to label correctness on their own |
| Small sample | 9 tasks and 40 pairs | Report counts and cases, not rates |

Xiong 2018 rests on a related assumption: a correct patch leaves passing tests behaving as before and changes failing ones ([Xiong 2018](https://doi.org/10.1145/3180155.3180182)). Running each test on the base commit lets you check that assumption pair by pair.

## Research questions it supports

1. **How do patches differ?** The distribution of levels per pair type (gold×agent, agent×agent) and per agent.
2. **What do the generated tests show?** For each "differs" verdict, the share that survives the validity checks, and the level the valid ones reach.
3. **Does "resolved" hide real differences?** Pairs where both patches pass SWE-bench-Live yet land at L4.
4. **How far do differences reach?** The reach tag across L2 to L4, from target function to user-visible.
5. **How much is under-specified?** The share of U, compared with PatchDiff's 66.2% uncertain.

## References

Papers marked "not read in full" were read from abstracts or summaries only; check them before relying on a detail.

- [Badihi 2021](https://doi.org/10.1109/msr52588.2021.00084) (not read in full): EqBench, equivalent and non-equivalent program pairs.
- [Budd 1982](https://doi.org/10.1007/bf00625279) (not read in full): limits of testing for correctness and equivalence.
- [Ceka 2026](https://doi.org/10.1145/3832285): clone analysis of agent versus developer patches on SWE-bench.
- [Falleri 2014](https://doi.org/10.1145/2642937.2642982) (not read in full): GumTree, AST differencing.
- [Godlin 2009](https://doi.org/10.1145/1629911.1630034) (not read in full): regression verification.
- [Hawblitzel 2013](https://doi.org/10.1007/978-3-642-38574-2_20) (not read in full): conditional equivalence of program versions.
- [Lahiri 2012](https://doi.org/10.1007/978-3-642-31424-7_54) (not read in full): SymDiff, semantic diff.
- [Le 2019](https://doi.org/10.1109/icse.2019.00064): reliability of patch correctness labels.
- [Luo 2014](https://doi.org/10.1145/2635868.2635920) (not read in full): flaky tests.
- [Madeyski 2014](https://doi.org/10.1109/tse.2013.44) (not read in full): the equivalent mutant problem.
- [Mechtaev 2018a](https://doi.org/10.1145/3241980) (not read in full): test-equivalence analysis.
- [Mechtaev 2018b](https://doi.org/10.1145/3180155.3180247) (not read in full): repair against a reference implementation.
- [Person 2008](https://doi.org/10.1145/1453101.1453131) (not read in full): differential symbolic execution.
- [Qi 2015](https://doi.org/10.1145/2771783.2771791) (not read in full): plausible versus correct patches.
- [Ren 2004](https://doi.org/10.1145/1035292.1029012) (not read in full): Chianti, change impact analysis.
- [Roy 2009](https://doi.org/10.1016/j.scico.2009.02.007) (not read in full): code clone types.
- [Smith 2015](https://doi.org/10.1145/2786805.2786825) (not read in full): overfitting in program repair.
- [Ugare 2026](https://arxiv.org/abs/2603.01896): LLM agents judging patch equivalence (preprint).
- [Wang 2026](https://doi.org/10.1145/3744916.3764576): PatchDiff, differential patch testing on SWE-bench.
- [Wei 2025](https://doi.org/10.18653/v1/2025.emnlp-main.1718) (not read in full): EquiBench, LLM equivalence checking.
- [Xiong 2018](https://doi.org/10.1145/3180155.3180182): patch correctness from test behaviour similarity.
- [Yu 2025](https://doi.org/10.18653/v1/2025.acl-long.189) (not read in full): UTBoost, test augmentation for SWE-bench.
