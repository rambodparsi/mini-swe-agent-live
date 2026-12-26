# Patch behavior analysis

Both patches add a warning when `print_graph_basic` reports option conflicts.
The sole code difference is the warning tag: Patch 1 uses `options_conflict`,
while Patch 2 uses `risk`. The warning message and its position are identical.

`Cli.run` dispatches graph commands, whose graph presentation reaches
`print_graph_basic`. Thus an ordinary CLI command that constructs a graph with
conflicting recipe-provided dependency options exposes the change without
calling the printer directly. A graph without conflicts does not reach the new
warning and should not distinguish the patches.

Inputs to reveal the difference:

1. A dependency with a numeric option defaulting to 1, and two consumers,
   one accepting that default and the other requesting 2, combined in a root graph. With default warning handling the
   warning text includes the different tag.
2. The same graph with `core:skip_warnings=['options_conflict']`: Patch 1's
   warning is suppressed, whereas Patch 2's warning remains visible.
3. The same graph with `core:warnings_as_errors=['risk']`: Patch 2's warning
   becomes a command error, whereas Patch 1's warning does not match and the
   command can finish successfully.

The tests will use TestClient's public CLI runner and output, with local recipe
exports only, following existing option-conflict and warning-handling tests.
No project implementation will be replaced or inspected by the tests. Actual
assertions and CLI outcomes will be checked with difftest before submission.

## Observed validation

`difftest /work/test_diff.py` confirmed all three distinctions:

- `test_cli_run_conflict_warning_tag`: passes Patch 1, fails Patch 2. The
  default CLI output under Patch 1 contains the `WARN: options_conflict:` prefix.
- `test_cli_run_skip_options_conflict_warning`: passes Patch 1, fails Patch 2.
  The option-conflict summary remains present, but only Patch 1 suppresses
  the added warning message with this configuration.
- `test_cli_run_risk_warning_is_fatal`: fails Patch 1, passes Patch 2. Under
  Patch 2 the public CLI runner observes failure and the output contains
  `risk: There are options conflicts in the dependency graph`. Under Patch 1
  the command succeeds, so the runner's expected-error check fails.

The base version respectively fails, passes, and fails these tests. No validity
warnings were reported. Each test uses a fresh local client and recipe exports;
none needs package compilation or a remote service.
