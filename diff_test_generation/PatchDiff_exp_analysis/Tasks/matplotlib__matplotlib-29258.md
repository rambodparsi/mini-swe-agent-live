# matplotlib__matplotlib-29258

Bug, 150 words · [matplotlib/matplotlib](https://github.com/matplotlib/matplotlib) · issue [#29202](https://github.com/matplotlib/matplotlib/issues/29202) · PR [#29258](https://github.com/matplotlib/matplotlib/pull/29258)

Source: the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`. Field definitions and the cross-task table are in [Task_content_summary.md](Task_content_summary.md).

- **Summary:** the `fontsize` argument of `table()` has no effect.
- **Reproduction / failing test:** a runnable script that calls `ax.table(..., fontsize=30)`, with a screenshot of the result. No assertion; the failure is judged by eye.
- **Current behaviour:** "Specifying `fontsize` kwarg in `matplotlib.pyplot.table` doesn't have any effect."
- **Expected behaviour:** "A table with bigger font size."
- **Location hints:** `matplotlib.pyplot.table`, the `fontsize` kwarg, and `t.set_fontsize(30)`.
- **Suggested fix:** a workaround that points straight to the fix: calling `set_fontsize` after the table is built "works".
- **Scope:** clear for a given size. It says nothing about `fontsize=None`, which is the only place where the patches differ (L3a).
