# 2.6 File-level localization

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Patches touch every gold Python file in 65% (mini-SWE-agent), 66% (ami-agent) and 92% (TianxiCode) of tasks; touching all of them goes with much higher success.

## Question

Do the agents find the right files to change? And how much does finding them all matter for success?

## Why this analysis

A failed task can mean "never found the place" or "found it but fixed it wrong". Separating the two shows whether an agent's weakness is search (localization) or repair, the two phases of most issue-solving systems (Xia et al. 2024).

## Data and method

- Gold-passing tasks with a non-empty patch and at least one Python file in the gold patch (271 tasks;
  3 gold patches change no Python file).
- Gold files = non-test `.py` files changed by the gold patch; changelogs, docs and data files are left out
  (111 gold patches also change such files, which agents rarely touch and the tests do not check).
- Recall class per patch: touches all gold files, some, or none; precision = share of the patch's Python source
  files that are gold files.
- Resolved share within each recall class.

## Figures

### Figure 1. How completely patches cover the gold files

![How completely patches cover the gold files](localization.png)

(a) Share of patches touching all, some or none of the gold files. (b) Share resolved in each class; n = patches in the class.

**How to read it:** In (a), the dark segment is complete localization. In (b), the drop from left to right is what missing files costs.

## Result

- **mini-SWE-agent:** all gold files 65%, some 25%,
  none 10%; precision 88%.
  Resolved: 60% when all gold files are touched,
  19% when only some are.
- **ami-agent:** all gold files 66%, some 27%,
  none 6%; precision 92%.
  Resolved: 74% when all gold files are touched,
  49% when only some are.
- **TianxiCode:** all gold files 92%, some 7%,
  none 1%; precision 98%.
  Resolved: 82% when all gold files are touched,
  21% when only some are.
- Precision is high for all agents: when they edit a file it is usually a right one. The gap is recall:
  missing files, which grows with the number of files (3.7, 3.9).

## Tables

### Table 1. Localization per agent

Recall classes, file precision, and success within each recall class.

**How to read it:** High precision with low recall means the agent edits the right files but too few of them.

| agent | patches | all gold files (%) | some gold files (%) | no gold file (%) | precision (%) | resolved if all (%) | resolved if some (%) | resolved if none (%) |
|---|---|---|---|---|---|---|---|---|
| mini-SWE-agent | 271 | 64.9 | 24.7 | 10.3 | 88.1 | 59.7 | 19.4 | 7.1 |
| ami-agent | 263 | 66.5 | 27.4 | 6.1 | 92 | 73.7 | 48.6 | 37.5 |
| TianxiCode | 271 | 91.9 | 7 | 1.1 | 97.9 | 81.9 | 21.1 | 0 |

*Also as CSV: [`localization.csv`](localization.csv).*

## References

- Xia, C. S. et al. (2024). Agentless: Demystifying LLM-based software engineering agents. arXiv:2407.01489.

