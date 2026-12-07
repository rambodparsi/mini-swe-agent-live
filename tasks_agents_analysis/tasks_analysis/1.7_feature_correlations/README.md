# 1.7 Correlations between task features

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Fix-size measures cluster (lines–hunks ρ = 0.8); less clear issues need slightly bigger fixes (ρ = 0.21), so size and clarity must be modelled together.

## Question

Which task properties go together? In particular, are unclear issues also the ones with big fixes, and is issue length related to fix size?

## Why this analysis

If two features overlap, a raw difference in success attributed to one can belong to the other. This map tells Level 3 which features to model jointly (3.2) and which ones are almost the same measure.

## Data and method

- 12 features per task: issue length, traceback, description quality, clarity, file location, solution in the
  issue, fix files, hunks and lines, F2P and P2P tests, creation date.
- Labels become ordered scores (my choice): description quality repro = 3, partial = 2, text enough = 1,
  insufficient = 0; solution none = 0, partial = 1, complete in words = 2, exact patch = 3 ("misleading" left
  out); file location none = 0, keywords = 1, named or in a trace = 2; clarity keeps its 0 (clear) – 3 scale.
- Spearman rank correlation for each pair; pairs with p ≥ 0.05 are marked with a dot (Spearman 1904).

## Figures

### Figure 1. Spearman correlations between 12 task features

![Spearman correlations between 12 task features](correlations.png)

Lower triangle of the correlation matrix; red = positive, blue = negative, centred on 0; · = p ≥ 0.05.

**How to read it:** Look for dark cells: they are features that measure nearly the same thing. Clarity is scored so that higher means less clear, so a positive clarity–lines value means unclear issues need bigger fixes.

## Result

- **Fix-size measures cluster:** files–hunks ρ = 0.77, hunks–lines 0.8,
  files–lines 0.59. Level 3 uses lines and "2 or more files" as two size measures.
- **Clarity and size overlap, weakly:** less clear issues need somewhat bigger fixes (clarity–lines
  ρ = 0.21, p = 0.0002); issues with a reproduction need smaller ones
  (ρ = -0.17). So a raw clarity effect can be partly a size effect.
- The two specification labels agree moderately (description quality–clarity ρ = -0.42).
- Issue length is unrelated to fix size (ρ = 0.01), and the creation date is unrelated to
  everything (|ρ| ≤ 0.08).
- 27 of 66 pairs are significant at p < 0.05.

## Tables

### Table 1. All feature pairs, strongest first

Spearman ρ and p-value for each of the 66 pairs, sorted by absolute ρ.

**How to read it:** The top rows are near-duplicate measures; rows with p ≥ 0.05 show no reliable relation.

| feature a | feature b | rho | p |
|---|---|---|---|
| fix lines | fix hunks | 0.8 | 5.58e-68 |
| fix hunks | fix files | 0.77 | 6.21e-61 |
| fix lines | fix files | 0.59 | 5.73e-30 |
| clarity (0 = clear) | description quality (repro = 3) | -0.42 | 1.93e-14 |
| description quality (repro = 3) | issue length (words) | 0.42 | 3.86e-14 |
| file location given | has traceback | 0.42 | 4.44e-14 |
| F2P tests | fix hunks | 0.34 | 1.43e-09 |
| F2P tests | fix files | 0.33 | 4.79e-09 |
| has traceback | issue length (words) | 0.32 | 1.11e-08 |
| F2P tests | fix lines | 0.32 | 1.7e-08 |
| description quality (repro = 3) | has traceback | 0.28 | 5.95e-07 |
| solution in issue | description quality (repro = 3) | -0.28 | 1.7e-06 |
| file location given | issue length (words) | 0.25 | 1.39e-05 |
| fix files | description quality (repro = 3) | -0.24 | 3.49e-05 |
| fix hunks | description quality (repro = 3) | -0.21 | 0.000172 |
| fix lines | clarity (0 = clear) | 0.21 | 0.000215 |
| fix hunks | clarity (0 = clear) | 0.2 | 0.000528 |
| clarity (0 = clear) | issue length (words) | -0.18 | 0 |
| fix files | clarity (0 = clear) | 0.18 | 0 |
| file location given | description quality (repro = 3) | 0.17 | 0 |
| solution in issue | file location given | 0.17 | 0 |
| fix files | solution in issue | 0.17 | 0 |
| fix lines | description quality (repro = 3) | -0.17 | 0 |
| P2P tests | description quality (repro = 3) | 0.16 | 0.01 |
| file location given | clarity (0 = clear) | -0.15 | 0.01 |
| F2P tests | description quality (repro = 3) | -0.13 | 0.03 |
| F2P tests | clarity (0 = clear) | 0.12 | 0.04 |
| clarity (0 = clear) | has traceback | -0.11 | 0.05 |
| F2P tests | file location given | -0.11 | 0.05 |
| P2P tests | clarity (0 = clear) | -0.11 | 0.06 |

*First 30 of 66 rows; the full table is [`pairs.csv`](pairs.csv).*

## References

- Spearman, C. (1904). The proof and measurement of association between two things. American Journal of Psychology 15(1), 72–101.

