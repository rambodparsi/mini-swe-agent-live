# conan-io__conan-17183

Bug, 653 words · [conan-io/conan](https://github.com/conan-io/conan) · issue [#17101](https://github.com/conan-io/conan/issues/17101) · PR [#17183](https://github.com/conan-io/conan/pull/17183)

Source: the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`. Field definitions and the cross-task table are in [Task_content_summary.md](Task_content_summary.md).

- **Summary:** with `clean=True`, `Bazel.build` runs `bazel clean` without the `--bazelrc` startup options, so Bazel restarts its server.
- **Reproduction / failing test:** four steps, a `conanfile.py`, a `.bazelrc` and the Conan config, plus the warning "Running Bazel server needs to be killed, because the startup options are different". Running it needs Bazel and a Bazel project.
- **Current behaviour:** stated, including the two commands Conan runs: `bazel clean`, then `bazel --bazelrc=… build …`.
- **Expected behaviour:** implicit: both commands should use the same startup options.
- **Location hints:** a link to `conan/tools/google/bazel.py#L71`, plus `Bazel.build` and `_safe_run_command`.
- **Suggested fix:** full replacement code for `build()`, which adds the startup options to the clean command.
- **Scope:** partial. The issue and its proposed code cover only `clean` and `build`. The reporter's own `conanfile.py` also calls `bazel.test()`, which would hit the same restart, but the issue never mentions it. The gold patch also fixes `test()` and the Windows shutdown. mini and ami implemented the issue's own proposal.
