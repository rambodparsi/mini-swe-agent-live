# 1.5 LLM labels of the task specification

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** 35% of issues are fully clear, 52% include a reproducible example, 45% give no hint of the solution, and the file to change is named in only 24%.

## Question

How well specified are the tasks, judged with published annotation schemes: how clear is the issue, does it include a reproduction, does it already contain (part of) the solution, and does it say where to change code?

## Why this analysis

These labels describe difficulty from the specification side, separately from fix size. They let Level 3 test the common belief that unclear issues are what makes tasks hard, and they let us compare the benchmark with older ones (1.12).

## Data and method

- Labels by GPT-5.1 (medium reasoning), one run per label table (`minilab/scripts/label_tasks.py`, prompts in
  `minilab/configs/labeling/`), all 300 tasks, 0 invalid answers; stored in `task_analysis/labels.csv`.
- **Clarity** uses the SWE-bench Verified annotation question Q1.1 on the issue text only: 0 = well specified,
  1 = some blanks but a sensible interpretation, 2 = vague, 3 = almost impossible to know what is asked
  (Chowdhury et al. 2024).
- **Description quality, solution in description and location (file, function, line)** use the Agentless §6.1
  classification with the issue and the gold patch (Xia et al. 2024).

## Figures

### Figure 1. Distribution of the six labels

![Distribution of the six labels](labels.png)

Share of the 300 tasks per class; classes ordered from most to least help to the solver ("misleading", in orange, gives wrong help).

**How to read it:** Dark segments on the left mean more help in the issue; light segments on the right mean less.

## Result

- **Clarity:** 35% fully clear (0), 58% with some gaps (1), 7% vague or unclear (2–3).
- **Description quality:** 52% contain a reproducible example; 4% lack the information
  needed to solve the task.
- **Solution in the issue:** 45% none, 37% partial, 15% complete (in words or as
  an exact patch), 3% misleading.
- **Location:** the file is named exactly or appears in a stack trace in 24% of issues and the
  function in 25%; the line is not given at all in 79%.

## Tables

### Table 1. All label classes

For each label and class, the stored value, a readable name, the number and share of tasks.

**How to read it:** Shares within one label add up to 100%.

| label | column | class | name | tasks | share pct |
|---|---|---|---|---|---|
| Clarity (SWE-bench Verified Q1.1) | clarity | 0 | 0 well specified | 105 | 35 |
| Clarity (SWE-bench Verified Q1.1) | clarity | 1 | 1 some gaps | 174 | 58 |
| Clarity (SWE-bench Verified Q1.1) | clarity | 2 | 2 vague | 13 | 4.3 |
| Clarity (SWE-bench Verified Q1.1) | clarity | 3 | 3 unclear | 8 | 2.7 |
| Description quality (Agentless) | description_quality | repro | reproducible example | 155 | 51.7 |
| Description quality (Agentless) | description_quality | partial_repro | partial example | 15 | 5 |
| Description quality (Agentless) | description_quality | nl_enough | text is enough | 118 | 39.3 |
| Description quality (Agentless) | description_quality | insufficient | not enough info | 12 | 4 |
| Solution in description (Agentless) | solution_in_description | exact_patch | exact patch | 4 | 1.3 |
| Solution in description (Agentless) | solution_in_description | complete_nl | complete in words | 41 | 13.7 |
| Solution in description (Agentless) | solution_in_description | partial | partial | 110 | 36.7 |
| Solution in description (Agentless) | solution_in_description | none | none | 135 | 45 |
| Solution in description (Agentless) | solution_in_description | misleading | misleading | 10 | 3.3 |
| Location: file (Agentless) | location_file | nl_exact | named exactly | 38 | 12.7 |
| Location: file (Agentless) | location_file | stack_trace | in stack trace | 34 | 11.3 |
| Location: file (Agentless) | location_file | keywords | keywords only | 207 | 69 |
| Location: file (Agentless) | location_file | none | not given | 21 | 7 |
| Location: function (Agentless) | location_function | nl_exact | named exactly | 49 | 16.3 |
| Location: function (Agentless) | location_function | stack_trace | in stack trace | 25 | 8.3 |
| Location: function (Agentless) | location_function | keywords | keywords only | 182 | 60.7 |
| Location: function (Agentless) | location_function | none | not given | 44 | 14.7 |
| Location: line (Agentless) | location_line | nl_exact | named exactly | 28 | 9.3 |
| Location: line (Agentless) | location_line | stack_trace | in stack trace | 26 | 8.7 |
| Location: line (Agentless) | location_line | keywords | keywords only | 8 | 2.7 |
| Location: line (Agentless) | location_line | none | not given | 238 | 79.3 |

*Also as CSV: [`labels.csv`](labels.csv).*

### Table 2. Issues containing the exact patch or a misleading solution

Tasks whose issue already contains the exact fix, or suggests a wrong one.

**How to read it:** Open the links to check the label against the real issue.

| instance id | repo | solution in description | clarity |
|---|---|---|---|
| [aws-cloudformation__cfn-lint-3798](https://github.com/aws-cloudformation/cfn-lint/pull/3798) | aws-cloudformation/cfn-lint | misleading | 0 |
| [conan-io__conan-17725](https://github.com/conan-io/conan/pull/17725) | conan-io/conan | misleading | 0 |
| [deepset-ai__haystack-8992](https://github.com/deepset-ai/haystack/pull/8992) | deepset-ai/haystack | misleading | 1 |
| [flexget__flexget-4244](https://github.com/Flexget/Flexget/pull/4244) | Flexget/Flexget | misleading | 1 |
| [fonttools__fonttools-3682](https://github.com/fonttools/fonttools/pull/3682) | fonttools/fonttools | exact_patch | 0 |
| [huggingface__smolagents-405](https://github.com/huggingface/smolagents/pull/405) | huggingface/smolagents | misleading | 1 |

*Also as CSV: [`examples.csv`](examples.csv).*

## Caveats

Single LLM run without a manual check; the clarity scale used three human annotators in SWE-bench Verified.

## References

- Chowdhury, N. et al. (2024). Introducing SWE-bench Verified. OpenAI. https://openai.com/index/introducing-swe-bench-verified/
- Xia, C. S. et al. (2024). Agentless: Demystifying LLM-based software engineering agents. arXiv:2407.01489.

