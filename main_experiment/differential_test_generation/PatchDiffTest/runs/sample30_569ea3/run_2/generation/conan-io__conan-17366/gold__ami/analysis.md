# Patch comparison

Both patches add a warning inside `print_graph_basic` when the resolved graph
contains option conflicts. The warning text and condition are identical. Patch 1
uses `warn_tag="options_conflict"`; Patch 2 uses `warn_tag="risk"`.

`TestClient.run("graph info app")` invokes `Cli.run`, which dispatches the graph
command and reaches `print_graph_basic`. The existing options integration test
supplies a suitable graph: app requires libb and libc; both require liba, but libc
requests myoption=2 while the first path has already selected the default 1.
Exporting these recipes suffices; binaries and network access are unnecessary.

Three independently observable consequences of the tag difference:

1. With default warning settings, the CLI warning prefix names options_conflict
   under Patch 1 and risk under Patch 2. Test the emitted warning line.
2. With core:skip_warnings=['risk'], Patch 2 suppresses the conflict warning;
   Patch 1 still prints it. Test absence of the warning message, while checking
   that the ordinary conflict report remains visible.
3. With core:warnings_as_errors=['options_conflict'], Patch 1 fails the graph
   command, whereas Patch 2 completes successfully. Test successful CLI execution
   with this selective error configuration.

Graphs without conflicts do not reach the added warning and have no difference.
Wildcard policies matching both tags also cannot distinguish the patches.

## Observed validation

`difftest /work/test_diff.py` confirmed the default-tag test passes only Patch 1,
and the skip-risk and selective-error tests pass only Patch 2. The selective-error
case raises a CLI failure under Patch 1 and returns zero under Patch 2. All three
tests use the public TestClient interface without replacing project code.
