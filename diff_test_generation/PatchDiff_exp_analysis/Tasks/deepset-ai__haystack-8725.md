# deepset-ai__haystack-8725

Feature, 49 words · [deepset-ai/haystack](https://github.com/deepset-ai/haystack) · issue [#8653](https://github.com/deepset-ai/haystack/issues/8653) · PR [#8725](https://github.com/deepset-ai/haystack/pull/8725)

Source: the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`. Field definitions and the cross-task table are in [Task_content_summary.md](Task_content_summary.md).

- **Summary:** remove the deprecated `function` role and `ChatMessage.from_function`.
- **Reproduction / failing test:** none (a removal task).
- **Current behaviour:** "In Haystack 2.9.0, the `function` role will be deprecated, along with the class method `ChatMessage.from_function`."
- **Expected behaviour:** "In Haystack 2.10.0, we should remove them."
- **Location hints:** `ChatMessage`, `ChatMessage.from_function` and the `function` role.
- **Suggested fix:** yes: delete the two named items.
- **Scope:** clear: two named items, nothing else.
