# sissbruecker__linkding-989

Analysis: [task content](../../Tasks/sissbruecker__linkding-989.md) · [CPE labels](../../Tasks_analysis/sissbruecker__linkding-989.md)

"Same as gold?" compares each file's changes with the gold patch's changes to the same file, ignoring the `index` hash line and the function name git prints after each `@@` line. "no" can still mean the same code after formatting.

| Agent | Patch | File | + | − | Same as gold? |
| --- | --- | --- | --- | --- | --- |
| gold_patch | [gold_patch.diff](gold_patch.diff) | `bookmarks/models.py` | 13 | 0 | — |
| ami-agent | [ami-agent.diff](ami-agent.diff) | `bookmarks/models.py` | 11 | 0 | no |
| mini-swe-agent_gpt-6.1-sol | [mini-swe-agent_gpt-6.1-sol.diff](mini-swe-agent_gpt-6.1-sol.diff) | `bookmarks/models.py` | 19 | 0 | no |
| tianxicode_deepseek-flash | [tianxicode_deepseek-flash.diff](tianxicode_deepseek-flash.diff) | `bookmarks/models.py` | 13 | 0 | yes |
| tianxicode_deepseek-flash | [tianxicode_deepseek-flash.diff](tianxicode_deepseek-flash.diff) | `package-lock.json` | 2 | 2 | not in gold |
