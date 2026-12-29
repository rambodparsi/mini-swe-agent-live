# Behavioral comparison and test plan

Neither patch is assumed correct. Both patches leave an unset CPU count alone,
use `/m` for zero, and use `/m:N` for positive integers. Their sole difference
in command construction is a negative integer: Patch 1 maps every nonpositive
integer to `/m`, whereas Patch 2 maps only zero to `/m` and retains negative
integers as `/m:N`. The configuration is integer-typed; neither shown patch
adds a nonnegative restriction. Negative integer configuration is therefore the
input class to exercise, using the normal configuration API/profile parser.

* `_cmake_cmd_line_args`: the difference requires a Visual Studio generator.
  Since this function is private, do not call it directly. Exercise it through
  `CMake.test()` with a Visual Studio preset and a negative CPU count, observing
  the generated command captured by the repository's existing ConanFileMock.
  This same test covers the CMake.test target without duplicating a test.
* `MSBuild.command`: construct MSBuild with the existing recipe test fixture,
  ordinary Windows/MSVC settings and negative max_cpu_count configuration.
  Observe the returned command string through this public API.
* `CMake.test`: its build path invokes the argument helper, so the Visual Studio
  test-target command will contain `/m` under Patch 1 and `/m:N` under Patch 2.
* `Cli.run`: use TestClient to run a recipe whose build method prints the public
  MSBuild.command result. Supply a negative CPU count through a host profile;
  this checks the complete profile-to-recipe configuration path, rather than
  just setting a recipe's configuration directly.

Patch 2 also changes the public configuration-description text (MSBuild naming
and zero meaning all CPUs). That text does not change CMake.test or
MSBuild.command, and does not require a separate test of the requested command
construction paths.

Tests will assert command arguments only after observing actual patched runs.
No external CMake/MSBuild executable needs to run: the CMake fixture records
commands, and the CLI recipe prints MSBuild.command rather than executing it.

## Observed results

The exploratory difftest runs confirmed that negative configuration values are
accepted both by Conf.define and by the CLI profile parser. For count -2,
CMake.test generated `cmake --build "." --config Release --target RUN_TESTS -- /m`
on Patch 1, and the same command ending in `/m:-2` on Patch 2. MSBuild.command
likewise ended in `/m` versus `/m:-2`. With count -3 supplied through the CLI
profile, the printed MSBuild command ended in `/m` versus `/m:-3`. Assertions
use the observed Patch 1 behavior. The three tests cover distinct entry paths:
CMake test-target construction, direct MSBuild command construction, and CLI
profile configuration propagation. No private helper is called directly.
