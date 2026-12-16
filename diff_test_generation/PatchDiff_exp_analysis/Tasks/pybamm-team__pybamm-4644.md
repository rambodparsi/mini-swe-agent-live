# pybamm-team__pybamm-4644

Bug, 132 words · [pybamm-team/PyBaMM](https://github.com/pybamm-team/PyBaMM) · issue [#4637](https://github.com/pybamm-team/PyBaMM/issues/4637) · PR [#4644](https://github.com/pybamm-team/PyBaMM/pull/4644)

Source: the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`. Field definitions and the cross-task table are in [Task_content_summary.md](Task_content_summary.md).

- **Summary:** a variable added to a model after it is built fails when read from the solution, because `Symbol` has no `mesh`.
- **Reproduction / failing test:** three prose steps (build an SPM model, `model.variables.update(...)`, read `sol["name"]`) and the full traceback ending in "AttributeError: 'Power' object has no attribute 'mesh'". No code to run.
- **Current behaviour:** stated (traceback).
- **Expected behaviour:** implicit: no error.
- **Location hints:** `pybamm.solvers.processed_variable.py::process_variable()`, the `mesh` attribute, and `pybamm.Symbol` (in the title).
- **Suggested fix:** weak: the title says post-processing requires `Symbol` to have a mesh.
- **Scope:** `mesh` only. It is silent on `secondary_mesh`, which mini also initialises (L3b).
- **Outside the statement:** a maintainer comment points to initialising the attribute in `__init__`.
