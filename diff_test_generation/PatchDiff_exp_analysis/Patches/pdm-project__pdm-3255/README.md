# pdm-project__pdm-3255

Analysis: [task content](../../Tasks/pdm-project__pdm-3255.md) · [CPE labels](../../Tasks_analysis/pdm-project__pdm-3255.md)

"Same as gold?" compares each file's changes with the gold patch's changes to the same file, ignoring the `index` hash line and the function name git prints after each `@@` line. "no" can still mean the same code after formatting.

| Agent | Patch | File | + | − | Same as gold? |
| --- | --- | --- | --- | --- | --- |
| gold_patch | [gold_patch.diff](gold_patch.diff) | `news/3254.bugfix.md` | 1 | 0 | — |
| gold_patch | [gold_patch.diff](gold_patch.diff) | `src/pdm/models/session.py` | 2 | 1 | — |
| ami-agent | [ami-agent.diff](ami-agent.diff) | `src/pdm/models/session.py` | 6 | 3 | no |
| mini-swe-agent_gpt-6.1-sol | [mini-swe-agent_gpt-6.1-sol.diff](mini-swe-agent_gpt-6.1-sol.diff) | `src/pdm/models/session.py` | 5 | 3 | no |
| tianxicode_deepseek-flash | [tianxicode_deepseek-flash.diff](tianxicode_deepseek-flash.diff) | `src/pdm/models/session.py` | 6 | 3 | no |
