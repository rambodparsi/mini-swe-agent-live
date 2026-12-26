# Behavioral analysis

Both patches leave unset CPU counts unchanged, emit `/m` for zero, and emit
`/m:N` for positive integers. Their sole difference is a negative integer:
Patch 1 emits `/m`, whereas Patch 2 emits `/m:N`, retaining the negative number.
The configuration is retrieved with `check_type=int`; a negative integer meets
that type requirement. The patches do not introduce a range check.

## Target relationships and revealing inputs

- `conan/tools/cmake/cmake.py - _cmake_cmd_line_args`: the difference is active
  only for a generator containing `Visual Studio`. Use a Visual Studio generator
  and `tools.microsoft.msbuild:max_cpu_count=-2`. Because this helper is private,
  exercise it through `CMake.test()` and inspect the recorded public command.
- `conan/tools/microsoft/msbuild.py - MSBuild::command`: pass a solution filename
  with the same negative integer in the Conan configuration. Inspect the returned
  command string; no actual MSBuild process is needed.
- `conan/tools/cmake/cmake.py - CMake::test`: this selects the Visual Studio
  `RUN_TESTS` target and reaches `_cmake_cmd_line_args` through the build path.
  The same public CMake test covers both targets without duplicating the test.
- `conan/cli/cli.py - Cli::run`: use `TestClient.run` to create a local recipe whose
  build method prints `MSBuild(self).command("Project.sln")`. A Windows/MSVC
  profile with a negative max_cpu_count reaches the modified command builder
  through the real CLI, recipe loading, and configuration parsing.

Tests will inspect only public command strings/output and use the repository's
existing test helpers, without replacing project implementation. The three tests
cover the helper's CMake integration, direct MSBuild command generation, and
configuration propagation through the CLI. Expected values will be confirmed by
running difftest before finalizing.

## Observed validation

The final `difftest /work/test_diff.py` run reports all three tests passing with
Patch 1 and failing their bare-`/m` assertions with Patch 2 (and the base).
No validity warnings were reported. The direct MSBuild failure displays `/m:-2`
in Patch 2's returned command. CMake uses a real minimal `Settings` definition;
the CLI test uses a local profile and prints a command without executing MSBuild.
