# 1.11 Task typology

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Four kinds of task by clarity and fix size; under-specified tasks are more often large (odds ratio 2.5).

## Question

Can the tasks be sorted into a few meaningful kinds by the two main difficulty axes, specification and fix size, and are these axes independent?

## Why this analysis

A small, readable vocabulary ("agents fail on large, under-specified tasks") makes Level 3 easier to report (3.4). Whether the two axes are associated tells whether "under-specified" and "large" can be discussed separately.

## Data and method

- Specification (my cut): well specified = clarity 0 on the SWE-bench Verified scale, under-specified = clarity ≥ 1.
- Size (my cut): small fix = gold patch changes ≤ 26 lines (the median), large fix = more.
- Fisher's exact test for the association between the two cuts.

## Figures

### Figure 1. The four kinds of task

![The four kinds of task](typology.png)

Number and share of tasks in each kind; the title gives the odds ratio and Fisher p.

**How to read it:** If the axes were independent, the darker cells would sit in one row or one column only; a dark diagonal means the axes go together.

## Result

- Well specified / small fix: **70**; well specified / large fix:
  **35**; under-specified / small fix:
  **87**; under-specified / large fix:
  **108**.
- Under-specified tasks are more often large (odds ratio 2.5, Fisher p = 0.0003), in line with 1.7.

## Tables

### Table 1. Tasks per kind

The 2 × 2 table behind the figure.

**How to read it:** Rows = specification, columns = size.

| specification | small fix | large fix |
|---|---|---|
| well specified | 70 | 35 |
| under-specified | 87 | 108 |

*Also as CSV: [`counts.csv`](counts.csv).*

### Table 2. Two example tasks of each kind

The two earliest tasks of each kind, with their clarity and fix size.

**How to read it:** Use the links to get a feel for each kind.

| instance id | repo | typology | clarity | gold lines |
|---|---|---|---|---|
| [conan-io__conan-17092](https://github.com/conan-io/conan/pull/17092) | conan-io/conan | under-specified / large fix | 1 | 41 |
| [conan-io__conan-17102](https://github.com/conan-io/conan/pull/17102) | conan-io/conan | under-specified / large fix | 3 | 61 |
| [conan-io__conan-17123](https://github.com/conan-io/conan/pull/17123) | conan-io/conan | under-specified / small fix | 1 | 16 |
| [reflex-dev__reflex-4087](https://github.com/reflex-dev/reflex/pull/4087) | reflex-dev/reflex | under-specified / small fix | 1 | 4 |
| [tox-dev__tox-3388](https://github.com/tox-dev/tox/pull/3388) | tox-dev/tox | well specified / large fix | 0 | 332 |
| [pydata__xarray-9636](https://github.com/pydata/xarray/pull/9636) | pydata/xarray | well specified / large fix | 0 | 1131 |
| [pydata__xarray-9586](https://github.com/pydata/xarray/pull/9586) | pydata/xarray | well specified / small fix | 0 | 14 |
| [pytorch__torchtune-1806](https://github.com/pytorch/torchtune/pull/1806) | pytorch/torchtune | well specified / small fix | 0 | 21 |

*Also as CSV: [`examples.csv`](examples.csv).*

