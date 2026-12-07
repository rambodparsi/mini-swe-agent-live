# 3.7 Localization vs number of files and issue information

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** With 3 gold files, mini-SWE-agent touches all of them in 5% of tasks and ami-agent in 19% (TianxiCode 86%); naming the file in the issue barely helps.

## Question

What limits localization: the number of files to change, or whether the issue says where to look?

## Why this analysis

2.6 showed that missing gold files goes with failure. If issues that name the file help, better issue writing would help agents; if the number of files is what matters, the weakness is in the agent's search, not in the specification.

## Data and method

- Gold-passing tasks with a non-empty patch and at least one Python file in the gold patch; gold files =
  non-test `.py` files of the gold patch (as in 2.6).
- Share of patches touching all gold files, by number of gold files (1, 2, 3, 4+).
- The same share by whether the issue names a gold file (script match, 1.2); Fisher's exact test per agent.

## Figures

### Figure 1. Complete localization by number of files and by file named in the issue

![Complete localization by number of files and by file named in the issue](localization_vs_issue.png)

(a) Share of patches touching every gold file, by number of gold Python files. (b) Same share, split by whether the issue names a gold file; Fisher p per agent printed.

**How to read it:** A steep fall in (a) means the agent stops after the first file; similar bars in (b) mean the issue's hint does not matter.

## Result

- **1 gold file** (162 tasks): mini-SWE-agent 91%, ami-agent 94%, TianxiCode 98%.
- **2 gold files** (47 tasks): mini-SWE-agent 51%, ami-agent 40%, TianxiCode 87%.
- **3 gold files** (21 tasks): mini-SWE-agent 5%, ami-agent 19%, TianxiCode 86%.
- **4+ gold files** (41 tasks): mini-SWE-agent 7%, ami-agent 8%, TianxiCode 76%.
- **Naming the file in the issue barely helps:** mini-SWE-agent 64% → 68% (p = 0.57), ami-agent 66% → 68% (p = 0.78), TianxiCode 91% → 95% (p = 0.33).
- Localization fails on multi-file fixes, not on vague issues: mini-SWE-agent and ami-agent usually stop after
  one or two files.

## Tables

### Table 1. Complete localization by number of gold files

Percentage of patches touching all gold files, per agent, by number of gold Python files.

**How to read it:** The 1-file row is near 100% for everyone; differences appear from 2 files on.

| gold Python files | mini-SWE-agent | ami-agent | TianxiCode | tasks |
|---|---|---|---|---|
| 1 | 91.4 | 94.3 | 98.1 | 162 |
| 2 | 51.1 | 40.4 | 87.2 | 47 |
| 3 | 4.8 | 19 | 85.7 | 21 |
| 4+ | 7.3 | 8.1 | 75.6 | 41 |

*Also as CSV: [`by_number_of_files.csv`](by_number_of_files.csv).*

### Table 2. Complete localization by file named in the issue

The same percentage split by whether the issue names a gold file.

**How to read it:** Compare the two rows within each agent.

| issue names a gold file | mini-SWE-agent | ami-agent | TianxiCode | tasks |
|---|---|---|---|---|
| ✗ | 63.7 | 65.9 | 90.7 | 193 |
| ✓ | 67.9 | 67.9 | 94.9 | 78 |

*Also as CSV: [`by_file_named.csv`](by_file_named.csv).*

## References

- Xia, C. S. et al. (2024). Agentless: Demystifying LLM-based software engineering agents. arXiv:2407.01489.

