# Patch comparison and planned probes

Patch 1 changes diamond closure in DepsGraphBuilder: it overlays matching profile
options onto recipe requests and raises GraphOptionsConflictError on the first
remaining discrepancy. The new error's string names the dependency, the requesting
recipe, the option, the existing value, and the requested value. Patch 2 instead
retains conflict collection and emits an options_conflict warning from the graph
printer. Thus conflicting graphs are rejected by Patch 1 and can be printed by
Patch 2; matching profile overrides can resolve the conflict under Patch 1.

Use local exported recipes forming consumer -> left/right -> common. Left and
right request different values for a common option. No packages or network are
needed for graph info or graph loading.

Targets:
* GraphOptionsConflictError.__str__: a boolean option conflict exposes the new
  diagnostic through the CLI output (without importing a class absent in Patch 2).
* GraphAPI.load_graph_consumer: loading the diamond directly exposes whether
  graph loading raises an options conflict rather than returning a graph.
* Cli.exception_exit_error: a conflict returned by the graph API can be passed to
  this public error handler; check its rendered diagnostic and error status.
* Cli.run: graph info with conflicting dependency options can complete and warn
  under Patch 2, but raises under Patch 1. A profile override additionally tests
  the distinction between rejecting recipe requests and resolving effective
  values before conflict detection.

These are planned input classes; tests will be refined using observed difftest
results. Tests use public API calls, recipe files, and captured CLI output only.

## Observed results and final coverage

Direct graph loading does not propagate the new exception: Patch 1 stores it in
`graph.error`. Patch 2 returns `graph.error == False`. The boolean diagnostic test
checks the exact public string of that graph error under Patch 1, including both
references, both values, and the remediation advice.

With a profile setting `common/*:mode=False`, both patches can return the graph,
but only Patch 1 has an empty `graph.options_conflicts`: it overlays the profile
before comparing the closing request. Patch 2 records the recipe's True request
against the already-created False dependency. The API test checks this separate
profile-precedence behavior.

For the enum input `small` versus `large`, graph info under Patch 1 fails and the
CLI exception handler emits `ERROR: Option conflict: ...`. Patch 2 succeeds, so
it fails the error-status expectation. This tests error-handler output for a
non-boolean option through TestClient's real CLI invocation.

For JSON graph info with the boolean diamond, Patch 2 completes and emits
`WARN: options_conflict: There are options conflicts in the dependency graph`.
Patch 1 fails the command instead. This tests the nonfatal CLI/printer route,
including the warning newly introduced only by Patch 2.

The final difftest run distinguishes all four tests: the diagnostic, profile,
and error-handler cases pass with Patch 1; graph completion plus tagged warning
passes with Patch 2. No project code is replaced or inspected by these tests.
