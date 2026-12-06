# Task features of SWE-bench-Live lite, by outcome group

300 tasks; agents: ami-agent, mini-swe-agent_gpt-6.1-sol, tianxicode_deepseek-flash; groups are defined around `mini-swe-agent_gpt-6.1-sol`. Per-task data: the CSV files next to this page. Rebuild with `python -m minilab.scripts.task_tables`. LLM-labelled features stay *pending* until `labels.csv` is filled.

Categories and yes/no features: % of the group's tasks. Numbers: median [Q1–Q3]. A group is the set of tasks in
the column header; "solved by none" counts only tasks whose gold patch passes on our server.

## T1 task profile

*What is this task, and how did agents do on it?* Data: [`T1_task_profile.csv`](T1_task_profile.csv)

| task_type | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| bug_fix | 11% | 12% | 12% | 9% | 60% | 15% |
| feature_request | 3% | 1% | 18% | 6% | 40% | 0% |
| refactoring | 1% | 0% | 0% | 0% | 0% | 4% |
| pending | 85% | 86% | 71% | 85% | 0% | 81% |

| solved_by | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 2 [1–3] | 3 [3–3] | 0 [0–0] | 2 [2–2] | 1 [1–1] | 1 [0–1] |

| gold_passes | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 9% | 0% | 0% | 6% | 0% | 100% |
| True | 91% | 100% | 100% | 94% | 100% | 0% |

## T2 description quality

*Can the problem be understood from the issue?* Data: [`T2_description_quality.csv`](T2_description_quality.csv)

| description_quality | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| nl_enough | 6% | 6% | 18% | 8% | 40% | 8% |
| repro | 7% | 6% | 6% | 8% | 40% | 8% |
| partial_repro | 1% | 1% | 6% | 0% | 20% | 0% |
| insufficient | 1% | 0% | 0% | 0% | 0% | 4% |
| pending | 85% | 86% | 71% | 85% | 0% | 81% |

| clarity | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| 0 | 5% | 4% | 12% | 6% | 40% | 4% |
| 1 | 9% | 10% | 12% | 9% | 60% | 12% |
| 2 | 0% | 0% | 0% | 0% | 0% | 4% |
| 3 | 1% | 0% | 6% | 0% | 0% | 0% |
| pending | 85% | 86% | 71% | 85% | 0% | 81% |

| issue_words | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 151 [96.75–252.5] | 140 [91–238.75] | 155 [100–252] | 142 [87–319] | 193 [97–193] | 159.5 [101.5–284.5] |

| issue_words_quartile | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| Q1 short | 25% | 29% | 24% | 30% | 20% | 23% |
| Q2 | 25% | 30% | 18% | 21% | 20% | 19% |
| Q3 | 25% | 19% | 35% | 17% | 40% | 27% |
| Q4 long | 25% | 22% | 24% | 32% | 20% | 31% |

## T3 help in description

*Does the issue give away where or how to fix it?* Data: [`T3_help_in_description.csv`](T3_help_in_description.csv)

| location_file | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| nl_exact | 1% | 2% | 0% | 2% | 0% | 4% |
| stack_trace | 1% | 1% | 0% | 0% | 0% | 0% |
| keywords | 12% | 9% | 29% | 13% | 100% | 15% |
| none | 1% | 1% | 0% | 0% | 0% | 0% |
| pending | 85% | 86% | 71% | 85% | 0% | 81% |

| location_function | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| nl_exact | 1% | 0% | 6% | 4% | 0% | 4% |
| stack_trace | 0% | 0% | 0% | 0% | 0% | 0% |
| keywords | 11% | 10% | 24% | 11% | 80% | 8% |
| none | 2% | 4% | 0% | 0% | 20% | 8% |
| pending | 85% | 86% | 71% | 85% | 0% | 81% |

| location_line | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| nl_exact | 1% | 2% | 0% | 0% | 0% | 4% |
| stack_trace | 0% | 0% | 0% | 0% | 0% | 0% |
| keywords | 0% | 0% | 0% | 2% | 0% | 0% |
| none | 13% | 11% | 29% | 13% | 100% | 15% |
| pending | 85% | 86% | 71% | 85% | 0% | 81% |

| mentions_gold_file | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 77% | 70% | 76% | 85% | 100% | 69% |
| True | 23% | 30% | 24% | 15% | 0% | 31% |

| mentions_gold_function | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 64% | 59% | 65% | 64% | 100% | 58% |
| True | 36% | 41% | 35% | 36% | 0% | 42% |

| solution_in_description | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| none | 8% | 9% | 12% | 8% | 40% | 8% |
| partial | 5% | 2% | 12% | 6% | 40% | 12% |
| complete_nl | 1% | 2% | 0% | 0% | 20% | 0% |
| exact_patch | 0% | 0% | 0% | 2% | 0% | 0% |
| misleading | 0% | 0% | 6% | 0% | 0% | 0% |
| pending | 85% | 86% | 71% | 85% | 0% | 81% |

| has_code_block | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 34% | 32% | 41% | 40% | 20% | 50% |
| True | 66% | 68% | 59% | 60% | 80% | 50% |

| has_traceback | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 86% | 79% | 88% | 87% | 80% | 88% |
| True | 14% | 21% | 12% | 13% | 20% | 12% |

| has_expected_actual | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 86% | 85% | 82% | 85% | 100% | 73% |
| True | 14% | 15% | 18% | 15% | 0% | 27% |

| has_pr_or_commit_link | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 96% | 98% | 100% | 94% | 100% | 96% |
| True | 4% | 2% | 0% | 6% | 0% | 4% |

## T4 fix scope

*How big is the real fix (gold patch)?* Data: [`T4_fix_scope.csv`](T4_fix_scope.csv)

| gold_files | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 2 [1–3] | 1 [1–2] | 5 [2–9] | 2 [1–3] | 1 [1–2] | 2.5 [1–4.75] |

| gold_py_files | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 1 [1–2] | 1 [1–1] | 3 [1–7] | 1 [1–2] | 1 [1–2] | 1 [1–2.75] |

| gold_hunks | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 4 [2–7.25] | 2 [1–4.25] | 9 [6–32] | 4 [2–6] | 2 [1–2] | 7 [3–11.25] |

| gold_lines_added | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 18 [6–48.25] | 6.5 [3–16.5] | 50 [21–163] | 26 [9–49] | 9 [9–10] | 28 [14.25–71.5] |

| gold_lines_removed | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 5 [1–18.25] | 2 [1–6] | 24 [9–64] | 4 [1–12] | 2 [1–3] | 12 [3–21.75] |

| gold_functions | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 2 [1–6] | 1 [1–3] | 8 [4–18] | 3 [1–6] | 2 [2–3] | 3 [1.25–11.75] |

| multi_file | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 39% | 52% | 18% | 47% | 60% | 35% |
| True | 61% | 48% | 82% | 53% | 40% | 65% |

| test_patch_files | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 1 [1–2] | 1 [1–1] | 2 [1–6] | 1 [1–2] | 1 [1–2] | 1 [1–2] |

| fail_to_pass | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 2 [1–4] | 1 [1–2] | 5 [1–10] | 2 [1–4] | 1 [1–2] | 1 [1–2] |

| pass_to_pass | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 1709.5 [649.5–4074.25] | 2161.5 [934–5576.75] | 1711 [290–2992] | 1865 [595–4073] | 1245 [245–1774] | 1710 [296.5–4561.25] |

## T5 extra context

*What did each agent get besides the issue?* Data: [`T5_extra_context.csv`](T5_extra_context.csv)

| hints_words | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 44.5 [0–227.5] | 29.5 [0–174.75] | 14 [5–75] | 130 [15–485] | 30 [0–32] | 50.5 [0–311] |

| prompt_words_ami-agent | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 761.5 [644.5–1010.75] | 717 [630.5–943.5] | 767 [639–860] | 888 [687.25–1203] | 713 [670.75–774] | 833 [655–1436] |

| got_hints_ami-agent | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 32% | 34% | 24% | 23% | 60% | 31% |
| True | 68% | 66% | 76% | 77% | 40% | 69% |

| got_test_names_ami-agent | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 3% | 1% | 0% | 6% | 20% | 4% |
| True | 97% | 99% | 100% | 94% | 80% | 96% |

| prompt_words_mini-swe-agent_gpt-6.1-sol | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 862 [807.75–963.5] | 851 [802–949.75] | 866 [811–963] | 853 [798–1030] | 904 [808–904] | 870.5 [812.5–995.5] |

| got_hints_mini-swe-agent_gpt-6.1-sol | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 100% | 100% | 100% | 100% | 100% | 100% |

| got_test_names_mini-swe-agent_gpt-6.1-sol | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 99% | 100% | 100% | 100% | 80% | 100% |
| True | 1% | 0% | 0% | 0% | 20% | 0% |

| prompt_words_tianxicode_deepseek-flash | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| median [Q1–Q3] | 663 [608.75–764.5] | 652 [603–750.75] | 667 [612–764] | 654 [599–831] | 705 [609–705] | 671.5 [613.5–796.5] |

| got_hints_tianxicode_deepseek-flash | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 100% | 100% | 100% | 100% | 100% | 100% |

| got_test_names_tianxicode_deepseek-flash | all (n=300) | solved by all (n=80) | solved by none (gold passes) (n=17) | only mini-swe-agent_gpt-6.1-sol missed (n=53) | only mini-swe-agent_gpt-6.1-sol solved (n=5) | gold fails here (n=26) |
|---|---|---|---|---|---|---|
| False | 99% | 100% | 100% | 100% | 80% | 100% |
| True | 1% | 0% | 0% | 0% | 20% | 0% |

## Repositories with the most tasks

| repo | tasks | solved by all | solved by none | only focus missed |
|---|---|---|---|---|
| conan-io/conan | 30 | 8 | 1 | 12 |
| aws-cloudformation/cfn-lint | 26 | 0 | 2 | 0 |
| deepset-ai/haystack | 16 | 5 | 0 | 4 |
| matplotlib/matplotlib | 12 | 6 | 1 | 0 |
| reflex-dev/reflex | 12 | 2 | 2 | 2 |
| instructlab/instructlab | 11 | 0 | 3 | 1 |
| run-llama/llama_deploy | 8 | 1 | 1 | 2 |
| keras-team/keras | 7 | 3 | 0 | 1 |
| pdm-project/pdm | 7 | 2 | 0 | 0 |
| pvlib/pvlib-python | 7 | 5 | 0 | 1 |
