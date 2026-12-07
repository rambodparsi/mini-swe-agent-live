# 3.8 Solution in the issue

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** A complete solution in the issue raises success for every agent; TianxiCode produces near-gold patches for 59% of tasks whose issue contains no solution (others 2–13%).

## Question

When the issue already contains the fix, do agents use it? And where do near-gold patches come from when the issue contains no solution?

## Why this analysis

Tests whether "clear" issues help mainly because they hand over the answer (solution leakage, Aleithan et al. 2024). It is also a contamination check: a patch identical to the human fix without any solution in the issue is hard to explain unless the fix was seen in training or fetched from the internet.

## Data and method

- Gold-passing tasks grouped by the solution-in-description label (Agentless scheme, 1.5).
- Per group and agent: resolved share, and share of patches with ≥ 90% line overlap with the gold patch (2.5).

## Figures

### Figure 1. Success and gold-likeness by solution in the issue

![Success and gold-likeness by solution in the issue](solution_in_issue.png)

(a) Resolved share. (b) Share of patches ≥ 90% identical to gold. n = tasks per group.

**How to read it:** In (b), a high point at "none" means the agent writes the human fix without being told it.

## Result

- **Resolved, complete solution in words vs none:** mini-SWE-agent 64% vs
  48%, ami-agent 72% vs 67%, TianxiCode
  87% vs 75%.
- **Misleading solutions hurt** (9 tasks): mini-SWE-agent 0%, ami-agent
  33%, TianxiCode 67%.
- **Near-gold patches with no solution in the issue** (126 tasks): TianxiCode 59%,
  ami-agent 13%, mini-SWE-agent 2%. TianxiCode's near-gold patches do not
  come from the issue text.

## Tables

### Table 1. Success and gold-likeness by solution label

Resolved share and share of near-gold patches per agent and label.

**How to read it:** Groups with few tasks (exact patch, misleading) are noisy.

| solution in issue | mini-SWE-agent resolved (%) | ami-agent resolved (%) | TianxiCode resolved (%) | mini-SWE-agent ≥90% same as gold (%) | ami-agent ≥90% same as gold (%) | TianxiCode ≥90% same as gold (%) | tasks |
|---|---|---|---|---|---|---|---|
| exact_patch | 66.7 | 100 | 100 | 66.7 | 66.7 | 66.7 | 3 |
| complete_nl | 64.1 | 71.8 | 87.2 | 2.6 | 12.8 | 41 | 39 |
| partial | 36.1 | 56.7 | 73.2 | 2.1 | 7.2 | 53.6 | 97 |
| none | 47.6 | 67.5 | 74.6 | 2.4 | 12.7 | 58.7 | 126 |
| misleading | 0 | 33.3 | 66.7 | 0 | 11.1 | 33.3 | 9 |

*Also as CSV: [`by_solution_label.csv`](by_solution_label.csv).*

### Table 2. TianxiCode patches identical to gold although the issue gives no solution

The largest such tasks, with whether the run counts them as resolved.

**How to read it:** Open the issue and compare it with the pull request to see that the fix is not in the issue.

| instance id | repo | gold lines | resolved |
|---|---|---|---|
| [streamlink__streamlink-6381](https://github.com/streamlink/streamlink/pull/6381) | streamlink/streamlink | 217 | ✓ |
| [run-llama__llama_deploy-372](https://github.com/run-llama/llama_deploy/pull/372) | run-llama/llama_deploy | 189 | ✓ |
| [beetbox__beets-5682](https://github.com/beetbox/beets/pull/5682) | beetbox/beets | 176 | ✓ |
| [beetbox__beets-5457](https://github.com/beetbox/beets/pull/5457) | beetbox/beets | 158 | ✓ |
| [modelcontextprotocol__python-sdk-167](https://github.com/modelcontextprotocol/python-sdk/pull/167) | modelcontextprotocol/python-sdk | 155 | ✓ |
| [aws-cloudformation__cfn-lint-4051](https://github.com/aws-cloudformation/cfn-lint/pull/4051) | aws-cloudformation/cfn-lint | 93 | ✗ |

*Also as CSV: [`tianxi_identical_without_solution.csv`](tianxi_identical_without_solution.csv).*

## References

- Aleithan, R. et al. (2024). SWE-Bench+: Enhanced coding benchmark for LLMs. arXiv:2410.06992.
- Xia, C. S. et al. (2024). Agentless: Demystifying LLM-based software engineering agents. arXiv:2407.01489.

