# 1.4 Test profile

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Median 2 fail-to-pass tests; 48% of tasks are checked by a single test, and test count rises only weakly with fix size (ρ = 0.32).

## Question

How strictly is a fix checked? How many tests must flip from failing to passing (FAIL_TO_PASS, F2P), how many must keep passing (PASS_TO_PASS, P2P), and do bigger fixes come with more tests?

## Why this analysis

A task is resolved only if every F2P test passes and no P2P test breaks. With one F2P test, a narrow fix can be enough; with many, a partial fix fails. The F2P count is therefore a second difficulty measure besides fix size, and it is used in the Level 3 models.

## Data and method

- Source: `task_analysis/T4_fix_scope.csv` (`fail_to_pass`, `pass_to_pass` = lengths of the dataset's lists).
- Spearman rank correlation between F2P count and gold changed lines (Spearman 1904).

## Figures

### Figure 1. Fail-to-pass tests and fix size

![Fail-to-pass tests and fix size](tests.png)

(a) F2P tests per task (log-scaled bins). (b) F2P tests against gold fix size, both on log scales.

**How to read it:** The tall first bar in (a) is tasks checked by one test. In (b), a cloud rising to the right would mean bigger fixes have more tests; the printed ρ measures how strongly.

## Result

- **Median 2 F2P tests** (quartiles 1–4, maximum
  64); **48% of tasks are decided by a single test**.
- Median P2P is 1709 tests: the whole suite of the repository has to keep passing.
- F2P rises weakly with fix size (Spearman ρ = 0.32, p = 2e-08), so the two measures overlap but are not
  the same; Level 3 keeps both.

## Tables

### Table 1. F2P and P2P tests

Minimum, quartiles, median, maximum and mean number of tests per task.

**How to read it:** P2P counts are large because whole test suites must keep passing.

| tests | min | q1 | median | q3 | max | mean |
|---|---|---|---|---|---|---|
| F2P tests | 1 | 1 | 2 | 4 | 64 | 4.2 |
| P2P tests | 27 | 649.5 | 1,709.5 | 4,074.25 | 18,203 | 2,795.8 |

*Also as CSV: [`summary.csv`](summary.csv).*

### Table 2. Tasks by number of F2P tests

Tasks grouped by F2P test count.

**How to read it:** The first row is tasks where a single test decides.

| F2P tests | tasks |
|---|---|
| 1 | 145 |
| 2–3 | 75 |
| 4–10 | 53 |
| > 10 | 27 |

*Also as CSV: [`f2p_bins.csv`](f2p_bins.csv).*

### Table 3. Tasks with the most F2P tests

The five tasks with the most fail-to-pass tests.

**How to read it:** Many F2P tests usually come from parametrised tests of one behaviour.

| instance id | repo | fail to pass | gold lines |
|---|---|---|---|
| [kozea__weasyprint-2387](https://github.com/Kozea/WeasyPrint/pull/2387) | Kozea/WeasyPrint | 64 | 1201 |
| [keras-team__keras-20880](https://github.com/keras-team/keras/pull/20880) | keras-team/keras | 59 | 103 |
| [wemake-services__wemake-python-styleguide-3128](https://github.com/wemake-services/wemake-python-styleguide/pull/3128) | wemake-services/wemake-python-styleguide | 58 | 53 |
| [keras-team__keras-20396](https://github.com/keras-team/keras/pull/20396) | keras-team/keras | 42 | 342 |
| [ipython__ipython-14838](https://github.com/ipython/ipython/pull/14838) | ipython/ipython | 36 | 158 |

*Also as CSV: [`most_tests.csv`](most_tests.csv).*

## References

- Spearman, C. (1904). The proof and measurement of association between two things. American Journal of Psychology 15(1), 72–101.

