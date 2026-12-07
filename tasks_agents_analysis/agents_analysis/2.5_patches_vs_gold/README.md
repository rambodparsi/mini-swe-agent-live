# 2.5 Patch characteristics vs the gold fix

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** mini-SWE-agent and ami-agent write fixes about 0.61× the gold size; TianxiCode's patch is identical to the gold patch in 44% of tasks.

## Question

What do the agents' patches look like compared with the reference fix: smaller or larger, how close in content, and do they edit tests?

## Why this analysis

Size relative to the gold fix shows under- or over-editing; content overlap shows how close an agent comes to the human solution (and, at the extreme, whether it reproduces it verbatim, a sign of leakage); editing test files can make tests pass for the wrong reason.

## Data and method

- Gold-passing tasks, non-empty patches; patches from `agent_runs/<agent>/preds/preds.json`.
- Size ratio = changed lines of the agent's patch ÷ changed lines of the gold patch.
- Overlap = shared changed source lines ÷ changed lines of either patch (Jaccard on (+/−, stripped line) pairs,
  test files left out); identical = overlap 1.
- Test files = path under `test/`, `tests/`, `testing/` or named `test_*.py` / `*_test.py`.

## Figures

### Figure 1. Size, content overlap and test edits

![Size, content overlap and test edits](patches.png)

(a) Size ratio per patch (log scale), thick tick = median (printed under the name); dashed = same size as gold. (b) Share of patches identical to gold (dark) and ≥ 90% overlapping (light). (c) Share editing test files.

**How to read it:** In (a), points below the dashed line are fixes smaller than the human one; in (b), a tall dark bar means many patches are copies of the gold fix.

## Result

- **Size:** median 13.5 (mini-SWE-agent), 10
  (ami-agent) and 22 (TianxiCode) changed lines vs 24
  for gold; relative to gold 0.61×, 0.59× and
  1.0×. 42% of mini-SWE-agent's
  and 43% of ami-agent's patches are less than half the gold size.
- **Content:** TianxiCode's patch is **identical to gold in 44%**
  of tasks (54% ≥ 90% overlap), against
  10% for ami-agent and 3%
  for mini-SWE-agent.
- **Tests:** ami-agent edits test files in 20% of patches,
  TianxiCode in 3%, mini-SWE-agent in 0%.

## Tables

### Table 1. Patch measures per agent and for the gold patch

Median size, share much smaller/larger than gold, content overlap with gold and test edits.

**How to read it:** The gold row is the reference (size ratio 1, overlap 100%).

| patches | median patch lines | median patch files | median size vs gold | smaller than half of gold (%) | more than twice gold (%) | identical to gold (%) | ≥ 90% same lines as gold (%) | edits test files (%) |
|---|---|---|---|---|---|---|---|---|
| mini-SWE-agent | 13.5 | 1 | 0.61 | 42.3 | 10.2 | 2.6 | 2.9 | 0 |
| ami-agent | 10 | 1 | 0.59 | 42.9 | 10.2 | 10.2 | 11.7 | 19.9 |
| TianxiCode | 22 | 1.5 | 1 | 9.1 | 6.2 | 44.2 | 53.6 | 2.6 |
| gold patch | 24 | 2 | 1 | 0 | 0 | 100 | 100 | 0 |

*Also as CSV: [`patch_vs_gold.csv`](patch_vs_gold.csv).*

### Table 2. Patches identical to gold, by repository

Number of patches whose changed lines equal the gold patch's, per agent and repository.

**How to read it:** Many identical patches concentrated in a few repositories point to those repositories being memorised.

| agent | repo | identical patches |
|---|---|---|
| TianxiCode | aws-cloudformation/cfn-lint | 20 |
| TianxiCode | conan-io/conan | 17 |
| TianxiCode | reflex-dev/reflex | 9 |
| TianxiCode | matplotlib/matplotlib | 8 |
| ami-agent | aws-cloudformation/cfn-lint | 6 |
| TianxiCode | instructlab/instructlab | 6 |
| TianxiCode | run-llama/llama_deploy | 5 |
| TianxiCode | streamlink/streamlink | 5 |
| TianxiCode | yt-dlp/yt-dlp | 4 |
| TianxiCode | Kozea/WeasyPrint | 4 |
| TianxiCode | keras-team/keras | 3 |
| TianxiCode | projectmesa/mesa | 3 |
| ami-agent | streamlink/streamlink | 3 |
| ami-agent | conan-io/conan | 2 |
| TianxiCode | shapely/shapely | 2 |
| TianxiCode | sphinx-doc/sphinx | 2 |
| TianxiCode | modelcontextprotocol/python-sdk | 2 |
| TianxiCode | dynaconf/dynaconf | 2 |
| TianxiCode | pydata/xarray | 2 |
| TianxiCode | python-babel/babel | 2 |
| TianxiCode | reata/sqllineage | 2 |
| ami-agent | matplotlib/matplotlib | 2 |
| TianxiCode | bridgecrewio/checkov | 2 |
| mini-SWE-agent | aws-cloudformation/cfn-lint | 2 |
| TianxiCode | beetbox/beets | 2 |
| ami-agent | instructlab/instructlab | 2 |
| ami-agent | reflex-dev/reflex | 2 |
| ami-agent | run-llama/llama_deploy | 1 |
| ami-agent | icloud-photos-downloader/icloud_photos_downloader | 1 |
| TianxiCode | beancount/beancount | 1 |

*First 30 of 61 rows; the full table is [`identical_by_repository.csv`](identical_by_repository.csv).*

### Table 3. Largest TianxiCode patches identical to gold

The largest gold fixes that TianxiCode reproduces exactly, and whether its run counts them as resolved.

**How to read it:** Reproducing a 100-line fix exactly without the solution in the issue is hard to explain without leakage.

| instance id | repo | gold lines | TianxiCode resolved |
|---|---|---|---|
| [joke2k__faker-2190](https://github.com/joke2k/faker/pull/2190) | joke2k/faker | 613 | ✓ |
| [dynaconf__dynaconf-1225](https://github.com/dynaconf/dynaconf/pull/1225) | dynaconf/dynaconf | 501 | ✓ |
| [streamlink__streamlink-6381](https://github.com/streamlink/streamlink/pull/6381) | streamlink/streamlink | 217 | ✓ |
| [instructlab__instructlab-2886](https://github.com/instructlab/instructlab/pull/2886) | instructlab/instructlab | 194 | ✓ |
| [run-llama__llama_deploy-372](https://github.com/run-llama/llama_deploy/pull/372) | run-llama/llama_deploy | 189 | ✓ |
| [beetbox__beets-5682](https://github.com/beetbox/beets/pull/5682) | beetbox/beets | 176 | ✓ |
| [beetbox__beets-5457](https://github.com/beetbox/beets/pull/5457) | beetbox/beets | 158 | ✓ |
| [modelcontextprotocol__python-sdk-167](https://github.com/modelcontextprotocol/python-sdk/pull/167) | modelcontextprotocol/python-sdk | 155 | ✓ |

*Also as CSV: [`identical_examples.csv`](identical_examples.csv).*

## Caveats

The evaluator replaces test files with the dataset's test patch, so editing tests does not by itself make a task pass; it shows how the agent worked (ami-agent had the failing test names in its prompt).

## References

- Aleithan, R. et al. (2024). SWE-Bench+: Enhanced coding benchmark for LLMs. arXiv:2410.06992.

