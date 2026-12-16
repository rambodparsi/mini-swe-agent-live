# conan-io__conan-17183

Analysis: [task content](../../Tasks/conan-io__conan-17183.md) · [CPE labels](../../Tasks_analysis/conan-io__conan-17183.md)

"Same as gold?" compares each file's changes with the gold patch's changes to the same file, ignoring the `index` hash line and the function name git prints after each `@@` line. "no" can still mean the same code after formatting.

| Agent | Patch | File | + | − | Same as gold? |
| --- | --- | --- | --- | --- | --- |
| gold_patch | [gold_patch.diff](gold_patch.diff) | `conan/tools/google/bazel.py` | 24 | 22 | — |
| ami-agent | [ami-agent.diff](ami-agent.diff) | `conan/tools/google/bazel.py` | 22 | 12 | no |
| mini-swe-agent_gpt-6.1-sol | [mini-swe-agent_gpt-6.1-sol.diff](mini-swe-agent_gpt-6.1-sol.diff) | `conan/tools/google/bazel.py` | 4 | 4 | no |
| tianxicode_deepseek-flash | [tianxicode_deepseek-flash.diff](tianxicode_deepseek-flash.diff) | `conan/tools/google/bazel.py` | 24 | 22 | yes |
