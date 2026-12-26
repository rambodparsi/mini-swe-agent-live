# Patch comparison

## Command generation

In `_cmake_cmd_line_args`, both patches use the identical outer condition:
`maxcpucount is not None and "Visual Studio" in generator`. Under that condition,
Patch 1 appends the result of a conditional expression, while Patch 2 appends
inside an if/else. Both evaluate `maxcpucount == 0` once, append `/m` for zero,
and otherwise append `/m:<value>`. Evaluation order and results are identical.
The handling of absent generators, other generators, jobs and verbosity is unchanged.
No supported input distinguishes these implementations.

In `MSBuild.command`, the same equivalence holds for string concatenation:
`cmd += conditional_expression` evaluates the selected string before concatenation,
just as the explicit if/else does. Unset, zero, positive, and negative integer
values therefore cannot distinguish the patches. Targets and other options are
unchanged.

`CMake.test` reaches the helper through its build path; since the helper's outputs
and exceptions are equivalent, this path supplies no distinguishing input either.
Similarly, `Cli.run` invoking a recipe that uses `MSBuild.command` has no difference
in generated command lines.

## Public configuration description

Patch 1 additionally changes the built-in description of
`tools.microsoft.msbuild:max_cpu_count`; Patch 2 leaves the old description.
This is public CLI output, not a command-generation difference. `Cli.run` dispatches
`config list`, whose output exposes configuration descriptions. The supported input
`config list` should display the MSBuild/all-available-CPUs description in Patch 1
and the older msvc description in Patch 2. One CLI test can distinguish this actual
observable difference without reading source or private state. No separate tests
will be invented for the three equivalent targets.
