# amoffat__sh-744

Feature, 142 words · [amoffat/sh](https://github.com/amoffat/sh) · issue [#743](https://github.com/amoffat/sh/issues/743) · PR [#744](https://github.com/amoffat/sh/pull/744)

Source: the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`. Field definitions and the cross-task table are in [Task_content_summary.md](Task_content_summary.md).

- **Summary:** `await sh.command(...)` should be able to return the `RunningCommand` instead of a string.
- **Reproduction / failing test:** a usage snippet (`result = await sh.ssh(...)`, then `result.stdout`), which shows the API wanted, not a failure.
- **Current behaviour:** "the definition of `RunningCommand.__await__` is hard-coded to return `str(self)`."
- **Expected behaviour:** "I'd like a kwarg that returns a RunningCommand even on async await."
- **Location hints:** `RunningCommand.__await__` and `_return_cmd`.
- **Suggested fix:** two options: make `_return_cmd` affect await (the reporter's preference), or add any option that can be passed to `bake`.
- **Scope:** open. It says nothing about whether a failed command should still raise when awaited. That is exactly where the patches split (L4, regressive gold).
