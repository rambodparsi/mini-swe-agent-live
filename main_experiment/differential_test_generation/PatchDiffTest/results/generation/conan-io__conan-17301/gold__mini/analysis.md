# Patch comparison and test plan

Both implementations fetch tools.microsoft.msbuild:max_cpu_count as an integer.
For an unset value neither adds a parallelism flag; positive values produce
/m:N in both; zero produces /m in both. For any negative integer Patch 1
produces /m whereas Patch 2 produces /m:N, preserving the negative value.
The configuration lookup does not impose a nonnegative range. Negative integers
therefore exercise the accepted integer configuration interface, without asking
an actual MSBuild executable to accept the generated switch.

For CMake, this difference is conditional on a Visual Studio generator. Other
generators do not use this setting for a parallelism flag. CMake.test calls the
build path, which calls _cmake_cmd_line_args and forwards its result after --.
A Visual Studio preset and max_cpu_count=-3 reveal the difference in the recorded
RUN_TESTS command. One test covers both CMake.test and _cmake_cmd_line_args using
the existing ConanFileMock command recorder; it never calls the private helper.

MSBuild.command directly includes the different switch. Cli.run reaches it via
create, package building, and a recipe's build method. A local recipe printing
MSBuild(self).command('Project.sln'), with max_cpu_count=-7 in its host profile,
reveals the difference in CLI output. One integration test covers both
MSBuild.command and Cli.run, avoiding a redundant direct helper test. This also
checks that profile parsing and the build lifecycle preserve the negative value.
No external build tool or network service is needed.

Patch 2 additionally changes the configuration description. This is observable
in configuration-listing CLI commands, but it does not reach MSBuild.command
and is not an additional behavior of the specified build-command targets.

Plan: probe these two public paths under difftest, then assert the exact
parallelism tokens observed under Patch 2. The tests use no private access,
source inspection, or replacement of project code.

## Observed results

Diagnostic difftest runs observed:
- Patch 1 CMake: cmake --build "." --config Release --target RUN_TESTS -- /m
- Patch 2 CMake: cmake --build "." --config Release --target RUN_TESTS -- /m:-3
- Patch 1 CLI: msbuild "Project.sln" /p:Configuration="Release" /p:Platform=x64 /verbosity:Quiet /m
- Patch 2 CLI: msbuild "Project.sln" /p:Configuration="Release" /p:Platform=x64 /verbosity:Quiet /m:-7

Assertions select the observed Patch 2 behavior. Both tests also pass on the
base revision, which already preserves negative counts. Coverage is shared
across callers and callees to avoid duplicating the same difference at both
levels of a single execution path.
