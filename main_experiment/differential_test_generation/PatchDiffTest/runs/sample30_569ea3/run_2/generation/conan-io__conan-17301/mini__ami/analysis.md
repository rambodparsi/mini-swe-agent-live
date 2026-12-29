# Patch behavior analysis

Both patches use the same condition (`maxcpucount is not None`) and produce the same values. A conditional expression in Patch 1 is expanded into an if/else in Patch 2. For MSBuild.command, Python parses the conditional expression on the right of `+=` as a whole, so both versions append exactly the same string.

- `_cmake_cmd_line_args`: no semantic difference. Unset max_cpu_count adds nothing; zero adds `/m` for Visual Studio; nonzero integers add `/m:<value>` for Visual Studio. Other generators do not receive this option. Both patches preserve all other behavior. No distinguishing input identified.
- `MSBuild.command`: no semantic difference. Unset max_cpu_count adds nothing; zero appends ` /m`; other integers append ` /m:<value>`. Targets and other arguments are unaffected. No distinguishing input identified.
- `CMake.test`: calls through the build helper to the equivalent argument-generation changes. Visual Studio with zero, nonzero or unset max_cpu_count cannot distinguish these patches, nor can other generators. No distinguishing input identified.
- `Cli.run`: recipes calling MSBuild.command have equivalent behavior under both patches. However, Patch 1 additionally changes the public configuration description for `tools.microsoft.msbuild:max_cpu_count`; Patch 2 leaves the old description intact. The public `config list` CLI command should expose this metadata difference through Cli.run. This is a CLI metadata difference, not a difference in the MSBuild.command call path. Input: `config list`, looking at the description associated with this configuration key. Patch 1 describes MSBuild and explains the zero value; Patch 2 describes msvc without that explanation.

The test will use TestClient.run to exercise the public CLI without reading source code or replacing project code. No direct calls to the private CMake helper are needed or permitted.

## Observed validation

`difftest /work/test_diff.py` reports that `test_Cli_run_config_list_max_cpu_count_description` passes under Patch 1 and fails under Patch 2 and the base version. The asserted description was therefore observed under Patch 1. No validity warnings were reported. The other three targets have no distinguishing tests because the changed executable expressions are semantically equivalent.
