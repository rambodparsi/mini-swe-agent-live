# Patch comparison and planned observations

Patch 1 changes diamond closure in DepsGraphBuilder: incoming dependency options
are merged with the profile options for the dependency's context. A remaining
mismatch is recorded and raises the new GraphOptionsConflictError. Its string
includes the selected dependency reference, option and selected value, followed
by the requesting recipe reference and requested value. Patch 2 does not add
this exception or reject the diamond; it only adds an options_conflict-tagged
warning when print_graph_basic prints recorded conflicts.

Public-interface inputs to expose these differences:

* GraphOptionsConflictError.__str__: export a diamond in which left requests
  dep:mode=one and right requests dep:mode=two. Load the consumer graph and
  stringify its public error field. Patch 1 should provide the detailed conflict
  message; Patch 2 should instead return a graph without that error. Avoid
  importing the newly added class, which does not exist under Patch 2.
* GraphAPI.load_graph_consumer: use the same diamond with profile option
  dep/*:mode=profile. Both branches should use the profile selection. Patch 1
  should suppress recipe/profile discrepancies while Patch 2 still records
  recipe requests as conflicts. Inspect public graph.options_conflicts.
* Cli.exception_exit_error: obtain a real conflict from the graph API and pass
  it through the public exception handler. Observe its exit status and emitted
  diagnostic. This covers CLI error presentation, rather than just str().
* Cli.run: run graph info on an unresolved diamond using the public CLI. The
  Patch 1 path fails graph expansion, whereas Patch 2 prints a graph and the
  new tagged warning. Check that printer warning, as distinct from direct
  exception rendering.

Observed with difftest: graph loading catches the conflict and returns it in
graph.error under Patch 1; Patch 2 returns graph.error=False. The exception
handler returns 1 for the Patch 1 conflict. With a profile override, Patch 1
returns an empty options_conflicts dictionary, while Patch 2 records right
requesting mode=two against the selected profile value. The Patch 2 CLI emits
"WARN: options_conflict: There are options conflicts in the dependency graph";
Patch 1 fails before this printer warning. The final CLI test checks this
observed warning directly rather than changing warning policy.
All recipes are local exports, so no network or binary build is necessary.
Tests will use only public APIs and public graph fields; no project code will
be replaced or inspected. Exact assertions will be based on difftest results.

Final tests each check one observable: exact error formatting, profile-aware
conflict bookkeeping, exception-handler exit status, and printer warning
emission. The first three pass under Patch 1 and the last under Patch 2.
