# Behavioral comparison

Both patches read `tools.microsoft.msbuild:max_cpu_count` as an integer.
They agree when it is absent (no switch), zero (`/m`), or positive
(`/m:<value>`). They differ for every negative integer: Patch 1 treats all
nonpositive integers as `/m`; Patch 2 treats only zero specially and retains
negative integers as `/m:<value>`.

The configuration is an integer setting; the shown implementations do not
impose a nonnegative bound. Use -2 as the distinguishing input through the
normal configuration API/profile syntax.

## Target paths and planned observations

* `conan/tools/cmake/cmake.py - _cmake_cmd_line_args`: the difference applies
  only to Visual Studio generators. Exercise it indirectly through public
  `CMake.test()` with Visual Studio 16 2019 and inspect the command recorded by
  the repository's ConanFileMock. Do not call the private helper. No-generator,
  Ninja, Makefiles, and other non-Visual-Studio inputs do not distinguish patches.
* `conan/tools/microsoft/msbuild.py - MSBuild::command`: construct MSBuild
  with Windows/MSVC settings and the negative configuration, then inspect the
  returned command tokens. No real MSBuild installation is needed.
* `conan/tools/cmake/cmake.py - CMake::test`: the same CMake test covers this
  public entry point and the argument helper: test selects RUN_TESTS, delegates
  to the build path, and forwards the differing switch to the recorded command.
* `conan/cli/cli.py - Cli::run`: use TestClient to create a minimal recipe whose
  build method prints `MSBuild(self).command(...)`. A Windows profile with the
  negative configuration reaches Cli.run, recipe build, then MSBuild.command.
  Inspect the emitted command without executing MSBuild or contacting a remote.

One test will cover both CMake targets; separate tests cover direct command
construction and propagation through profile parsing and CLI execution.
Assertions will be checked against difftest observations and retain Patch 1's
observed `/m` output (neither patch is assumed correct).

## Observed results

Difftest confirmed that -2 is accepted in direct configuration and in the
CLI profile. Patch 1 emits `cmake --build "." --config Release --target
RUN_TESTS -- /m`; Patch 2 emits the same command ending in `/m:-2`.
Direct MSBuild returns `msbuild "Project.sln" /p:Configuration="Release"
/p:Platform=x64 /m` under Patch 1 and the same command ending `/m:-2` under
Patch 2. The recipe run through the CLI prints these same respective MSBuild
commands. The final assertions compare the last command token with Patch 1's
observed `/m`, rather than executing any Windows build tool.
