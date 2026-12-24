# Patch comparison

## Command construction

The changes in `_cmake_cmd_line_args` and `MSBuild.command` are equivalent.
Both patches first check `maxcpucount is not None`. They then select `/m`
for zero and `/m:<value>` otherwise. Patch 1 uses a conditional expression;
Patch 2 uses an if/else. In the MSBuild case the conditional expression is
the right-hand side of `+=`, so the existing command is retained in both
branches. Both implementations use the same configuration retrieval and type
checking. Unset, zero, positive, negative, and invalid configuration inputs
therefore do not distinguish these functions. CMake's generator guard and
verbosity handling are also identical.

`CMake.test` reaches the helper through `_build`, so it inherits no semantic
difference. Likewise, `Cli.run` executing a recipe that calls MSBuild.command
will produce identical command strings under the two patches.

## Observable configuration metadata difference

Only Patch 1 changes the built-in description for
`tools.microsoft.msbuild:max_cpu_count`. This is public CLI output, not merely
a source comment. `Cli.run` dispatches `config list` to the configuration
listing command, which obtains the built-in descriptions from the config API.
The JSON formatter exposes the description as a string value.

Input `config list tools.microsoft.msbuild:max_cpu_count --format=json`
should reveal this difference: Patch 1 describes MSBuild and documents zero
as using all CPUs, while Patch 2 retains the original msvc description.
A single test of this CLI output covers the metadata difference. There are
no differentiating tests for the other three targets, and no reason to
repeat the same metadata difference through multiple output formats.

## Observation plan

First run the CLI listing with difftest and print the output, then assert the
exact description observed under one patch. Tests use only TestClient's
public run/output interface; no project code is replaced or inspected.

## Observed results

The observation run confirmed that Patch 1 returns:
`Argument for the /m when running MSBuild to build parallel projects. Use 0 to use all available CPUs`
while Patch 2 (and base) returns:
`Argument for the /m when running msvc to build parallel projects`.
The final test asserts the exact Patch 1 value. This distinguishes Cli.run
via its config-list dispatch, not via its equivalent MSBuild recipe path.
