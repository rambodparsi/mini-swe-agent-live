# 1.8 Task type vs size and clarity

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Feature requests need bigger fixes (median 37 vs 20 lines) and are less often fully clear (84% vs 55% with clarity ≥ 1).

## Question

Are feature requests bigger, or less clearly written, than bug reports? In other words, is "task type" a separate difficulty factor or a stand-in for size and clarity?

## Why this analysis

Benchmarks often report results by task type (e.g. SWE-PolyBench). If feature requests are simply larger and vaguer, a "feature request" penalty in success is really a size or clarity effect; Level 3 (3.2) separates them.

## Data and method

- Task type from the GPT-5.1 label; refactoring and other are pooled (too few tasks).
- Fix size compared between bug fixes and feature requests with the Mann–Whitney U test (Mann & Whitney 1947);
  clarity ≥ 1 with Fisher's exact test.

## Figures

### Figure 1. Fix size, clarity and reproductions by task type

![Fix size, clarity and reproductions by task type](task_type.png)

(a) Gold fix size per task (log scale), jittered points with the median as a thick tick and printed in blue. (b) Share of tasks rated clarity ≥ 1 (not fully clear) and share with a reproducible example.

**How to read it:** Compare the medians in (a); in (b) light bars higher than dark bars mean issues that are vague and rarely reproducible.

## Result

- **Feature requests need bigger fixes:** median 37 vs 20 lines for bug
  fixes (Mann–Whitney p = 0.0003).
- **They are less often fully clear:** 84% vs 55% have clarity ≥ 1 (odds ratio
  4.0, Fisher p = 4e-06).
- **They rarely include a reproduction** (13% vs 73%) or a traceback
  (2% vs 20%): there is no failing behaviour to show.
- So task type is entangled with size and clarity; 3.2 tests whether it adds anything on its own.

## Tables

### Table 1. Profile of each task type

Number of tasks, median fix lines and files, share not fully clear, share with a reproducible example, share with a traceback, median issue length.

**How to read it:** Compare the bug-fix and feature-request rows; the last row has only a few tasks.

| task type | tasks | median fix lines | median fix files | clarity ge1 pct | reproducible example pct | traceback pct | median issue words |
|---|---|---|---|---|---|---|---|
| bug fix | 197 | 20 | 2 | 55.3 | 72.6 | 20.3 | 178 |
| feature request | 93 | 37 | 3 | 83.9 | 12.9 | 2.2 | 125 |
| refactor/other | 10 | 48.5 | 2.5 | 80 | 0 | 0 | 86.5 |

*Also as CSV: [`by_type.csv`](by_type.csv).*

### Table 2. Largest fixes of each task type

The two largest gold fixes per task type.

**How to read it:** Large feature requests are new functionality spread over several files.

| instance id | repo | type3 | gold lines | clarity |
|---|---|---|---|---|
| [kozea__weasyprint-2387](https://github.com/Kozea/WeasyPrint/pull/2387) | Kozea/WeasyPrint | bug fix | 1201 | 3 |
| [pydata__xarray-9636](https://github.com/pydata/xarray/pull/9636) | pydata/xarray | bug fix | 1131 | 0 |
| [python-telegram-bot__python-telegram-bot-4617](https://github.com/python-telegram-bot/python-telegram-bot/pull/4617) | python-telegram-bot/python-telegram-bot | feature request | 1526 | 2 |
| [reflex-dev__reflex-4711](https://github.com/reflex-dev/reflex/pull/4711) | reflex-dev/reflex | feature request | 1313 | 1 |
| [run-llama__llama_deploy-372](https://github.com/run-llama/llama_deploy/pull/372) | run-llama/llama_deploy | refactor/other | 189 | 2 |
| [pvlib__pvlib-python-2341](https://github.com/pvlib/pvlib-python/pull/2341) | pvlib/pvlib-python | refactor/other | 128 | 0 |

*Also as CSV: [`examples.csv`](examples.csv).*

## References

- Rashid, M. S. et al. (2025). SWE-PolyBench: A multi-language benchmark for repository level evaluation of coding agents. arXiv:2504.08703.
- Mann, H. B. & Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger than the other. Annals of Mathematical Statistics 18(1), 50–60.

