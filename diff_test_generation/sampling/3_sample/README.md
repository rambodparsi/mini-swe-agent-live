# Stratified sample of 10 tasks

[Sampling overview](../README.md)

**Pool:** tasks whose gold patch passes and that all three agents (mini-SWE-agent, ami-agent, TianxiCode) resolve (80 tasks). **Strata:** task type × clarity, from the issue text only.
**Allocation:** proportional, largest remainder. **Seed:** 40 (the first 40
draws, from seed 0, broke a constraint; see below).

![Strata in pool and sample](strata.png)

Share of each stratum in the pool (grey) and in the sample (blue); numbers = tasks.

## Strata and allocation

| stratum | pool | pool pct | exact | sample |
|---|---|---|---|---|
| bug fix / clear | 33 | 41.2 | 4.12 | 4 |
| bug fix / not clear | 25 | 31.2 | 3.12 | 3 |
| feature request / clear | 5 | 6.2 | 0.62 | 1 |
| feature request / not clear | 14 | 17.5 | 1.75 | 2 |
| refactoring/other | 3 | 3.8 | 0.38 | 0 |

**How to read it:** `exact` = pool share × 10; every stratum first gets the whole part of `exact`, and the remaining
tasks go to the largest remainders. A stratum too small for one task gets 0.

## Selected tasks

| instance id | stratum | repo | task type | clarity | issue words | has traceback | has code block | month |
|---|---|---|---|---|---|---|---|---|
| [conan-io__conan-17183](https://github.com/conan-io/conan/pull/17183) | bug fix / clear | conan-io/conan | bug_fix | 0 | 653 | ✗ | ✓ | 2024-10 |
| [matplotlib__matplotlib-29258](https://github.com/matplotlib/matplotlib/pull/29258) | bug fix / clear | matplotlib/matplotlib | bug_fix | 0 | 150 | ✗ | ✓ | 2024-12 |
| [pdm-project__pdm-3255](https://github.com/pdm-project/pdm/pull/3255) | bug fix / clear | pdm-project/pdm | bug_fix | 0 | 204 | ✗ | ✓ | 2024-11 |
| [sissbruecker__linkding-989](https://github.com/sissbruecker/linkding/pull/989) | bug fix / clear | sissbruecker/linkding | bug_fix | 0 | 141 | ✗ | ✗ | 2025-02 |
| [pvlib__pvlib-python-2249](https://github.com/pvlib/pvlib-python/pull/2249) | bug fix / not clear | pvlib/pvlib-python | bug_fix | 1 | 115 | ✗ | ✓ | 2024-10 |
| [pybamm-team__pybamm-4644](https://github.com/pybamm-team/PyBaMM/pull/4644) | bug fix / not clear | pybamm-team/PyBaMM | bug_fix | 1 | 132 | ✓ | ✓ | 2024-12 |
| [yt-dlp__yt-dlp-11425](https://github.com/yt-dlp/yt-dlp/pull/11425) | bug fix / not clear | yt-dlp/yt-dlp | bug_fix | 1 | 485 | ✓ | ✓ | 2024-11 |
| [deepset-ai__haystack-8725](https://github.com/deepset-ai/haystack/pull/8725) | feature request / clear | deepset-ai/haystack | feature_request | 0 | 49 | ✗ | ✗ | 2025-01 |
| [amoffat__sh-744](https://github.com/amoffat/sh/pull/744) | feature request / not clear | amoffat/sh | feature_request | 1 | 142 | ✗ | ✓ | 2025-01 |
| [wireservice__csvkit-1274](https://github.com/wireservice/csvkit/pull/1274) | feature request / not clear | wireservice/csvkit | feature_request | 1 | 95 | ✗ | ✗ | 2025-02 |

**How to read it:** one row per selected task; the id links to its GitHub pull request. `sample_instances.txt` lists
the ids one per line, ready for a run.

## Constraints

| constraint | holds |
|---|---|
| one task per repository | ✓ |
| at least one short issue (< 91 words) | ✓ |
| at least one long issue (> 239 words) | ✓ |
| at least one issue with a traceback | ✓ |
| at most 2 tasks from the same month | ✓ |

Short / long issue = fewer than 91 / more than 239 words (first and third quartile of the pool).

Seeds 0–39 were rejected. How often each constraint failed in those 40 draws:

| constraint | draws failing it |
|---|---|
| at most 2 tasks from the same month | 38 |
| one task per repository | 27 |
| at least one issue with a traceback | 5 |
| at least one long issue (> 239 words) | 1 |
| at least one short issue (< 91 words) | 1 |


## Method

1. Pool: tasks whose gold patch passes and that all three agents (mini-SWE-agent, ami-agent, TianxiCode) resolve.
2. Stratum of each task: task type (bug fix, feature request, refactoring/other) × clarity (clear = 0, not clear ≥ 1);
   refactoring and other are pooled into one stratum because they are rare.
3. Allocation of 10 tasks by largest remainder (Hamilton's method) on the pool shares.
4. Within each stratum, a simple random sample of the allocated size (`pandas.sample`, `random_state` = seed).
5. The draw is kept only if every constraint holds; otherwise seed + 1 is tried.

Rerun: `python -m minilab.scripts.sample_tasks --pool solved --n 10 --seed 0`.