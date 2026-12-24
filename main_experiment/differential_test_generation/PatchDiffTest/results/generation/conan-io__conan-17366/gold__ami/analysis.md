# Behavioral analysis

Both patches add the same warning in `print_graph_basic`, conditional on a
nonempty `graph.options_conflicts`. Patch 1 tags it `options_conflict`; Patch 2
tags it `risk`. The differing hunk heading does not change the function being
modified. Graph resolution, conflict details, and warning message are unchanged.

`TestClient.run("graph info app")` invokes the public `Cli.run` dispatcher,
which runs graph info and its basic graph printer. The existing
`TestConflictOptionsWarnings.test_options_warnings` supplies a supported diamond:
app requires libb and libc; both require liba; liba defaults myoption to 1,
while libc requires myoption=2. This produces an option conflict without needing
binaries, builds, or remote access; all three dependencies are exported locally.

Observable differences to probe:

1. With `core:skip_warnings=['options_conflict']`, Patch 1 suppresses the new
   warning while Patch 2 emits it with `(risk)`. The informational conflict
   report remains visible under both. Use the diamond and `graph info app -nr`.
2. With `core:warnings_as_errors=['risk']`, Patch 2 promotes the warning to an
   error and fails the CLI command; Patch 1 still succeeds with a warning.
   Use the same diamond and graph-info command. This checks command failure,
   distinct from warning filtering.

Without tag-based configuration, the rendered tag itself also differs. Matching
patterns, including wildcard patterns, follow the existing warning handling.
There is no difference for graphs without option conflicts. Tests will cover
filtering and error promotion rather than repeat equivalent tag selections.

Tests use only public TestClient methods and output/return values, and recipe
inputs patterned on the existing integration test. No project code is replaced
or inspected by the tests. Probe runs will establish actual results before the
final assertions are written.

## Observations from difftest

The probe confirmed both graphs contain `Options conflicts`. With the skip
configuration, Patch 1 returns 0 and has no new conflict warning, whereas Patch 2
returns 0 and emits `WARN: risk: There are options conflicts in the dependency graph`.
With risk-as-error configuration, Patch 1 returns 0 and emits
`WARN: options_conflict: There are options conflicts in the dependency graph`;
Patch 2 emits `ERROR: risk: There are options conflicts in the dependency graph`
and TestClient reports command failure. The final tests select Patch 1's observed
behavior for both independent differences. Missing binaries produce an unrelated
graph warning on successful graph-info runs; the tests do not depend on that warning.
