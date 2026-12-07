# 2.4 Outcome categories

[All analyses](../../README.md) · [This level](../README.md)

**In one sentence:** mini-SWE-agent and TianxiCode fail only by submitting wrong patches; ami-agent also has 9 empty patches, and 64 of its runs hit the turn limit.

## Question

How does each agent fail: a wrong patch, an empty patch, or an evaluation error? And for ami-agent, how did its runs end?

## Why this analysis

"Not resolved" lumps together different failures. An empty patch means the agent gave up or crashed; a wrong patch means it produced something that did not pass the tests. They call for different fixes and must be kept apart before Level 3 explains failures by task features.

## Data and method

- Each task × agent is placed in exactly one outcome: resolved; empty patch (no diff); evaluation error (the
  evaluator reported an error and the task is not resolved); patch fails tests (all other unresolved tasks).
- ami-agent's trajectory files record how each run ended (`exitReason`: completed, max_turns, error; missing file
  = no trajectory).

## Figures

### Figure 1. Outcome of every run

![Outcome of every run](outcomes.png)

(a) Outcome of each agent's 300 runs. (b) ami-agent only, outcomes split by how the run ended.

**How to read it:** In (a), anything that is not dark blue is a failure; the colour says which kind. In (b), compare the dark share of each row.

## Result

- **mini-SWE-agent:** 123 resolved, 177 wrong patches, 0 empty,
  0 evaluation errors.
- **ami-agent:** 189 resolved, 99 wrong patches, 9 empty,
  3 evaluation errors.
- **TianxiCode:** 213 resolved, 87 wrong patches, 0 empty,
  0 evaluation errors.
- ami-agent: 225 runs completed (148 resolved),
  **64 hit the turn limit** and 35 of these still resolved
  the task; 10 tasks have no trajectory file.
- Data note: ami-agent's results list 6 tasks both as errors and as resolved; they are
  counted as resolved here. Per-task evaluator reports are not in the repository, so a patch that did not apply
  cannot be told apart from one that failed tests.

## Tables

### Table 1. Outcomes per agent

Number of tasks in each outcome per agent.

**How to read it:** Each row adds up to 300.

| agent | resolved | patch fails tests | empty patch | evaluation error |
|---|---|---|---|---|
| mini-SWE-agent | 123 | 177 | 0 | 0 |
| ami-agent | 189 | 99 | 9 | 3 |
| TianxiCode | 213 | 87 | 0 | 0 |

*Also as CSV: [`outcomes.csv`](outcomes.csv).*

### Table 2. ami-agent outcomes by exit reason

How ami-agent's runs ended, split by outcome.

**How to read it:** `max_turns` runs ran out of turns but often still submitted a working patch.

| ami exit | resolved | patch fails tests | empty patch | evaluation error |
|---|---|---|---|---|
| completed | 148 | 75 | 2 | 0 |
| max_turns | 35 | 24 | 5 | 0 |
| no trajectory | 5 | 0 | 2 | 3 |
| error | 1 | 0 | 0 | 0 |

*Also as CSV: [`ami_exits.csv`](ami_exits.csv).*

