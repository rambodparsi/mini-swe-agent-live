# Task analysis (SWE-bench-Live lite, 300 tasks)

Task features in five tables, joined with how the agents in [`agent_runs/`](../agent_runs) did on each task.
Summaries by outcome group: [`TASK_TABLES.md`](TASK_TABLES.md). Per-task data: `T1_task_profile.csv` … `T5_extra_context.csv`.

| Table | Question | Scripted features | LLM-labelled features (source) |
|---|---|---|---|
| T1 | What is the task, how did agents do? | repository, solved by each agent, solved by (0–3), gold passes, group | task type (SWE-PolyBench classes; RealSWE method) |
| T2 | Can the problem be understood from the issue? | issue length | clarity (SWE-bench Verified rubric, Q1.1); description quality (Agentless §6.1) |
| T3 | Does the issue give away where or how to fix it? | mentions gold file / function, code block, traceback, expected-vs-actual, PR/commit link | solution in description; location at file, function, line (Agentless §6.1) |
| T4 | How big is the real fix? | gold patch files, hunks, lines, functions, multi-file; test files; FAIL_TO_PASS, PASS_TO_PASS | – |
| T5 | What else did each agent get? | hints length; per agent: prompt length, got hints, got failing-test names | – |

## LLM labels

Prompts: [`minilab/configs/labeling/`](../minilab/configs/labeling), one per prompt, following each source's layout and
wording (the source is noted at the top of each file). One run per table; the labeller never sees agent results.
T1 and clarity see only the issue text (as in RealSWE and the SWE-bench Verified form); description quality, solution
and location see the issue and the gold patch (as in Agentless).

```bash
python -m minilab.scripts.label_tasks run T1 --tasks task_analysis/label_sample.txt   # pilot: 45 tasks (label_sample.txt)
python -m minilab.scripts.label_tasks run T2 --tasks task_analysis/label_sample.txt
python -m minilab.scripts.label_tasks run T3 --tasks task_analysis/label_sample.txt
python -m minilab.scripts.label_tasks collect     # → labels.csv (read by task_tables) and label_review.csv
python -m minilab.scripts.task_tables             # rebuild the tables with the labels
```

Model `openai/gpt-5.1`, reasoning effort medium. Every answer is kept with its prompt, model, time and cost in
`llm_labels/<prompt>/<task>.json`; a run skips tasks already answered. Review: fill `your_label` in
`label_review.csv` where you disagree. After the review, run the same commands without `--tasks` for all 300 tasks.
