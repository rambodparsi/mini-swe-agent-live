# Behavioral differences

Patch 1 changes diamond closure: incoming dependency option requests are merged
with matching host/build profile options, then compared with the existing node.
A remaining discrepancy records the conflict and raises the new
GraphOptionsConflictError internally. The public graph API catches that error
and returns it in `graph.error`. Its string describes the dependency, option,
existing value, requesting recipe, and requested value.

Patch 2 preserves the existing graph-building behavior: record conflicts but
reuse the existing dependency, returning `graph.error == False`. Its graph
printer additionally emits a warning tagged `options_conflict`. Warning
suppression can therefore permit successful CLI execution under Patch 2, whereas
Patch 1's graph error is fatal regardless of warning suppression.

# Inputs and coverage

All fixtures export local leaf/1.0, left/1.0, and right/1.0 recipes, with an
application requiring left followed by right. Both branches require leaf. The
leaf has a boolean shared option. Explicit profiles avoid machine-dependent
settings, and graph resolution uses no remotes.

1. GraphOptionsConflictError.__str__: left requests shared=False and right
   requests shared=True using recipe defaults. Rendering the returned graph
   error gives the exact detailed diagnostic under Patch 1, versus `False`
   under Patch 2.
2. GraphAPI.load_graph_consumer: right sets leaf's shared option to True in
   configure(), while the profile explicitly sets it to False. Patch 1 applies
   the profile while checking the closing diamond and returns an empty conflict
   mapping. Patch 2 records the configure-time discrepancy. This is distinct
   from the default-option conflict: neither API call reports a fatal error.
3. Cli.exception_exit_error: the default-option diamond supplies a real graph
   error under Patch 1. Passing it to the CLI handler returns exit code 1.
   Patch 2 returns no graph error, failing the prerequisite assertion.
4. Cli.run: graph info on the default-option diamond, with the options_conflict
   warning disabled in global.conf, completes successfully under Patch 2 but
   fails with the fatal option conflict under Patch 1. TestClient.run exercises
   the actual CLI dispatcher and checks command completion.

# Observed validation

The final difftest run distinguishes all four tests without validity warnings.
The formatting, profile-reconciliation, and exception-handler tests pass only
with Patch 1. The warning-suppression CLI test passes only with Patch 2.
