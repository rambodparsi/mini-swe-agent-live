# 1.12 Comparison with published label distributions

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** Live lite looks at least as well specified as SWE-bench Lite and SWE-bench: fewer exact patches, missing information or misleading solutions in the issues.

## Question

Is SWE-bench-Live lite better or worse specified than the older benchmarks, using the same annotation schemes?

## Why this analysis

Places the benchmark among earlier work: low success on Live is often attributed to harder or vaguer tasks. If its issues are at least as well specified, other explanations (recency, repositories, environment) gain weight.

## Data and method

- Our shares from the GPT-5.1 labels on the 300 lite tasks.
- Published: Agentless's manual classification of SWE-bench Lite (exact patch 4.3%, missing information 10.0%,
  misleading 5.0%; Xia et al. 2024) and OpenAI's SWE-bench Verified report (38.3% of sampled SWE-bench tasks
  flagged for underspecified problem statements, severity 2–3; Chowdhury et al. 2024).

## Figures

### Figure 1. Our label shares vs published ones

![Our label shares vs published ones](vs_published.png)

Grey = published benchmark, dark blue = SWE-bench-Live lite.

**How to read it:** A dark bar lower than its grey neighbour means the problem is rarer in Live lite.

## Result

- **exact patch in issue:** 1.3% here vs 4.3% in SWE-bench Lite, Agentless (Xia et al. 2024).
- **missing critical info:** 4.0% here vs 10.0% in SWE-bench Lite, Agentless (Xia et al. 2024).
- **misleading solution:** 3.3% here vs 5.0% in SWE-bench Lite, Agentless (Xia et al. 2024).
- **under-specified (severity 2–3):** 7.0% here vs 38.3% in SWE-bench, SWE-bench Verified report (Chowdhury et al. 2024).
- The comparison is indicative only: one LLM annotator here, humans there, and Verified took the worst of three
  annotators' scores.

## Tables

### Table 1. Ours vs published

Share of tasks with each specification problem, ours and published, with the published source.

**How to read it:** Compare the two percentage columns row by row.

| problem | ours pct | published pct | published source |
|---|---|---|---|
| exact patch in issue | 1.3 | 4.3 | SWE-bench Lite, Agentless (Xia et al. 2024) |
| missing critical info | 4 | 10 | SWE-bench Lite, Agentless (Xia et al. 2024) |
| misleading solution | 3.3 | 5 | SWE-bench Lite, Agentless (Xia et al. 2024) |
| under-specified (severity 2–3) | 7 | 38.3 | SWE-bench, SWE-bench Verified report (Chowdhury et al. 2024) |

*Also as CSV: [`comparison.csv`](comparison.csv).*

## References

- Xia, C. S. et al. (2024). Agentless: Demystifying LLM-based software engineering agents. arXiv:2407.01489.
- Chowdhury, N. et al. (2024). Introducing SWE-bench Verified. OpenAI. https://openai.com/index/introducing-swe-bench-verified/
- Aleithan, R. et al. (2024). SWE-Bench+: Enhanced coding benchmark for LLMs. arXiv:2410.06992.

