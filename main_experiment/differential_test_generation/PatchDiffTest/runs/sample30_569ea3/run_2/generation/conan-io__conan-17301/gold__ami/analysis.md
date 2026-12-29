# Behavioral analysis

The two patches agree when tools.microsoft.msbuild:max_cpu_count is unset, zero,
or positive. They differ when it is a negative integer: Patch 1 treats all
nonpositive configured integers as the bare /m switch; Patch 2 treats only zero
that way and emits /m:<value> for negative integers. The configuration lookup
shown in the patches checks integer type, not a positive-value constraint.

Targets and revealing inputs:

* conan/tools/cmake/cmake.py - _cmake_cmd_line_args: the difference is gated on
  a Visual Studio generator. Exercise it indirectly through the public
  CMake.build() method with Visual Studio 14 2015 and max_cpu_count=-2.
  Inspect the command recorded by the repository's ConanFileMock, without
  calling the private helper. Non-Visual-Studio generators do not reveal it.
* conan/tools/microsoft/msbuild.py - MSBuild::command: call command('project.sln')
  with max_cpu_count=-2 and inspect the returned command string.
* conan/tools/cmake/cmake.py - CMake::test: this public method selects RUN_TESTS
  for Visual Studio and reaches the changed command-line helper through its
  build path. Use the same negative configuration and inspect the recorded
  command. No actual compiler or CMake subprocess is needed.
* conan/cli/cli.py - Cli::run: use TestClient.run to execute a local recipe's
  build method, which calls MSBuild.command and prints the result. Put the
  negative integer in the profile so the observation also covers configuration
  parsing and propagation through the real CLI path. No actual MSBuild process
  or network access is required.

Each test will assert the Patch 1 command spelling after observing actual
results with difftest. There is one test per target, with the private helper
covered only through a public method.

## Observed validation

Difftest confirmed the above difference in all four paths. For -2, Patch 1
emits a separate /m token while Patch 2 emits /m:-2. The CLI accepts the
negative profile value and propagates it to MSBuild.command. Tests assert
the observed Patch 1 token; no private helper is called directly.
