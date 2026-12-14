# PatchDiff_exp_analysis

Analysis of the [PatchDiff_exp](../PatchDiff_exp) experiment: how candidate patches for the same SWE-bench-Live task differ, what the generated differential tests actually show, and how far each difference reaches into the software.

Each pair of patches gets a **Contextual Patch Equivalence (CPE) level**. The name reflects the idea behind the scale: each level says how much context is needed before two patches can be told apart (the target function, the whole program, or the issue and the project's contract).

| CPE level | Name | Meaning |
| --- | --- | --- |
| L0 | Identical | Same code after normalising layout and comments |
| L1 | Locally equivalent | The target function behaves the same on every input |
| L2 | Globally equivalent | The target function differs, but no caller or public entry point can observe it |
| L3 | Different, acceptable in context | Observable difference, but both patches meet the issue and the contract (L3a off-contract input, L3b benign extra, L3c alternative design) |
| L4 | Different in context | At least one patch fails the issue or the contract where the other does not |
| U | Undecided | Observable difference; the issue and docs do not say which behaviour is wanted |

## Files

| File | What it is |
| --- | --- |
| [CPE_framework.md](CPE_framework.md) | The framework: definitions, levels and their roots in the literature, tags, decision procedure, threats to validity, references |
| [CPE_labelling_guideline.md](CPE_labelling_guideline.md) | The step-by-step guideline used to label each pair, with the test validation checklist, edge cases, record format and worked examples |
| [CPE_labels_PatchDiff_exp.xlsx](CPE_labels_PatchDiff_exp.xlsx) | The labels for all 40 pairs (sheet *Pair labels*), the rerun and validity check of every generated test (*Test validation*), and each patch version's behaviour, probes and suite results (*Versions*) |

## Results at a glance (40 pairs, 9 tasks)

| CPE level | Pairs |
| --- | --- |
| L0 | 1 |
| L1 | 6 |
| L2 | 3 |
| L3 | 14 (L3a 6, L3b 8) |
| L4 | 16 |
| U | 0 |

- Every patch in all 9 tasks is resolved on SWE-bench-Live, so none of the 16 L4 differences is visible to the official evaluation.
- The gold patch is the worse side in 4 L4 pairs (sh-744 ×2, linkding-989, yt-dlp-11425).
- 123 generated differential tests count as valid evidence; many others assert internal state, monkeypatch internals or use inputs the software never produces. The generator also missed real differences (conan-17183 `test()`, yt-dlp-11425), which direct probes found.

## Status

Labels were produced by Claude as a single rater on 2026-12-14. The *Second rater* and *Agreed* columns are empty: the labels should be reviewed (start with the L4 pairs and the borderline csvkit-1274 pairs) before they are used in results.
