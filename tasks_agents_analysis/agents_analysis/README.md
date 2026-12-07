# Level 2: Agents

[All analyses](../README.md)

How the three agents perform, how they fail, what their patches look like compared with the reference fix, how much effort and money they spend, and why mini-SWE-agent stops early. Task features are not used yet, apart from the repository (2.11).

| Analysis | Question | Answer |
|---|---|---|
| [2.1 Resolve rates with confidence intervals](2.1_resolve_rates/README.md) | How many tasks does each agent resolve, on all 300 tasks and on the 274 tasks whose gold patch passes on our server, and how precise are these rates? | mini-SWE-agent 44.5%, ami-agent 63.5%, TianxiCode 75.9% of the 274 gold-passing tasks; the intervals do not overlap between mini-SWE-agent and the other two. |
| [2.2 Overlap of solved tasks](2.2_overlap_of_solved_tasks/README.md) | Do the agents solve the same tasks? Which tasks only one agent solves, and how many tasks would a combination of the three ("oracle") solve? | 80 tasks are solved by all three agents and 257/274 (94%) by at least one; 17 are solved by none. |
| [2.3 Pairwise McNemar tests](2.3_paired_tests/README.md) | Are the differences between agents real, given that every agent ran exactly the same tasks? | All three pairwise differences are significant on the same tasks (mini-SWE-agent vs ami-agent p = 3e-07; mini-SWE-agent vs TianxiCode p = 7e-14; ami-agent vs TianxiCode p = 0.003). |
| [2.4 Outcome categories](2.4_outcomes/README.md) | How does each agent fail: a wrong patch, an empty patch, or an evaluation error? And for ami-agent, how did its runs end? | mini-SWE-agent and TianxiCode fail only by submitting wrong patches; ami-agent also has 9 empty patches, and 64 of its runs hit the turn limit. |
| [2.5 Patch characteristics vs the gold fix](2.5_patches_vs_gold/README.md) | What do the agents' patches look like compared with the reference fix: smaller or larger, how close in content, and do they edit tests? | mini-SWE-agent and ami-agent write fixes about 0.61× the gold size; TianxiCode's patch is identical to the gold patch in 44% of tasks. |
| [2.6 File-level localization](2.6_localization/README.md) | Do the agents find the right files to change? And how much does finding them all matter for success? | Patches touch every gold Python file in 65% (mini-SWE-agent), 66% (ami-agent) and 92% (TianxiCode) of tasks; touching all of them goes with much higher success. |
| [2.7 Effort and cost](2.7_effort_and_cost/README.md) | How much effort (steps, time) and money does each agent spend per task and per resolved task? | Median steps: mini-SWE-agent 11, ami-agent 69.5, TianxiCode 31; cost per resolved task differs by about 2,514×. |
| [2.8 Effort vs outcome](2.8_effort_vs_outcome/README.md) | Do failed runs take more steps than successful ones, within each agent? | Failed runs are longer for every agent (median steps resolved vs failed: mini-SWE-agent 10 vs 12; ami-agent 65.5 vs 80.5; TianxiCode 30 vs 36). |
| [2.9 Termination reasons](2.9_termination/README.md) | Does mini-SWE-agent stop because it decides it is done, or because it hits its step or cost limit? How do the other agents' runs end? | All 300 mini-SWE-agent runs end by submitting; the longest used 39 of 100 calls and the most expensive $0.425 of $2: it stops by choice. |
| [2.11 Success by repository](2.11_success_by_repository/README.md) | Does each agent's success depend on the repository, and are there repositories where one agent is far better or far worse than the others? | Success depends strongly on the repository; the largest gap is cfn-lint (mini-SWE-agent 42%, ami-agent 85%, TianxiCode 4%). |
| [2.12 Our mini-SWE-agent run vs leaderboard entries](2.12_leaderboard_comparison/README.md) | Where does our mini-SWE-agent run sit among published SWE-bench-Live lite submissions? | Our mini-SWE-agent run (41.0%) sits 21–30 points below the four leaderboard entries. |

