# Patch comparison and planned public-interface coverage

Both command builders read tools.microsoft.msbuild:max_cpu_count as an integer.
For an absent value both patches omit the switch, for zero both emit /m, and
for a positive value both emit /m:N. For a negative integer (for example -3),
Patch 1 emits /m and Patch 2 emits /m:-3. The configuration accepts integers
without imposing a nonnegative range; no actual MSBuild invocation is needed.
For CMake this difference is gated on a Visual Studio generator. Other
CMake generators do not expose this difference.

Patch 2 also updates the built-in configuration description (MSBuild rather
than msvc, and documentation of zero). This is visible in configuration help,
but is independent of the requested MSBuild command call path; the tests below
focus on command behavior rather than description text.

## Targets and inputs

* conan/tools/cmake/cmake.py - _cmake_cmd_line_args: do not call this private
  function. Use CMake.test() with a Visual Studio preset, a Release Windows
  recipe, and max_cpu_count=-3. Its build command includes the helper's switch
  after the native-tool separator. Capture the command with the repository's
  existing ConanFileMock, as in its own CMake unit tests.
* conan/tools/microsoft/msbuild.py - MSBuild::command: construct MSBuild with
  Windows settings and integer max_cpu_count=-3, then inspect the public
  command() return value. Patch 2 retains the signed value; Patch 1 drops it.
* conan/tools/cmake/cmake.py - CMake::test: the same CMake test covers both
  this public entry point and the private helper transitively. Check the
  RUN_TESTS command and its native MSBuild arguments, not private state.
* conan/cli/cli.py - Cli::run: use TestClient.run(create ...) with a profile
  containing max_cpu_count=-3 and a recipe whose build() prints the public
  MSBuild.command() return value. This checks profile parsing and propagation
  through the real CLI installation/build path without invoking MSBuild.

Each target needs only one negative-input test: other integer classes cannot
separate the patches. The shared CMake test avoids duplicating the same path
solely to give the private helper its own test. Initial runs will print the
observed commands; final assertions will use values observed in those runs.

## Observed verification results

The final difftest run reports all three tests passing on the base and Patch 2,
and failing on Patch 1, with no validity warnings. The observed CMake command
is `cmake --build "." --config Release --target RUN_TESTS -- /m:-3` under
Patch 2 versus the same command ending in `/m` under Patch 1. Direct MSBuild
command generation and the CLI recipe's BUILD_COMMAND output likewise end
in `/m:-3` under Patch 2 and `/m` under Patch 1. Final assertions reproduce
these observed Patch 2 values, without judging which behavior is correct.
