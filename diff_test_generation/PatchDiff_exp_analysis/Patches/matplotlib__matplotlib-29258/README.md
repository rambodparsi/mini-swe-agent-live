# matplotlib__matplotlib-29258

Analysis: [task content](../../Tasks/matplotlib__matplotlib-29258.md) · [CPE labels](../../Tasks_analysis/matplotlib__matplotlib-29258.md)

"Same as gold?" compares each file's changes with the gold patch's changes to the same file, ignoring the `index` hash line and the function name git prints after each `@@` line. "no" can still mean the same code after formatting.

| Agent | Patch | File | + | − | Same as gold? |
| --- | --- | --- | --- | --- | --- |
| gold_patch | [gold_patch.diff](gold_patch.diff) | `lib/matplotlib/table.py` | 4 | 0 | — |
| ami-agent | [ami-agent.diff](ami-agent.diff) | `lib/matplotlib/table.py` | 4 | 0 | no |
| ami-agent | [ami-agent.diff](ami-agent.diff) | `lib/matplotlib/tests/test_table.py` | 114 | 95 | not in gold |
| mini-swe-agent_gpt-6.1-sol | [mini-swe-agent_gpt-6.1-sol.diff](mini-swe-agent_gpt-6.1-sol.diff) | `lib/matplotlib/table.py` | 5 | 0 | no |
| tianxicode_deepseek-flash | [tianxicode_deepseek-flash.diff](tianxicode_deepseek-flash.diff) | `lib/matplotlib/table.py` | 4 | 0 | yes |
