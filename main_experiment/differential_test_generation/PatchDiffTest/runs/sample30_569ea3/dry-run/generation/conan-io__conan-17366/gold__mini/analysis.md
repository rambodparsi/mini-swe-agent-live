# Behavioral analysis

Patch 1 leaves diamond expansion permissive: the dependency configuration selected
on the first branch is reused, conflicting recipe requests are recorded, and
`print_graph_basic` emits a risk warning. Patch 2 checks the closing branch against
the selected configuration and raises GraphOptionsConflictError for a disagreement.
Its diagnostic names the dependency, option, chosen value, requesting recipe and
requested value. Graph loading records that error for callers to handle.

Patch 2 additionally overlays profile options on the closing branch's recipe
requests before comparing values. A profile fixing the dependency's option to the
first branch's value therefore eliminates the conflict. Patch 1 still records the
recipe disagreement and warns when printing the graph.

Inputs: export dep/1.0 with boolean `shared` default False; export left/1.0 and
right/1.0, both requiring dep/1.0, requesting False and True respectively. A root
requires left before right, making the selected dep value deterministic.

Targets and intended observations:
* GraphOptionsConflictError.__str__: the unoverridden diamond produces a formatted
  option-conflict diagnostic only with Patch 2. Exercise it via normal CLI error
  rendering, without importing the class absent from Patch 1.
* Cli.run -> print_graph_basic: run graph info with a profile override
  `dep/*:shared=False`. Both patches can build this graph, but only Patch 1 prints
  the risk warning, since it records the overridden recipe disagreement.
* GraphAPI.load_graph_consumer -> _expand_require: load the unoverridden diamond
  directly through the public API; Patch 1 returns a usable graph whereas Patch 2
  returns a graph containing a fatal error.
* Cli.exception_exit_error: the unoverridden diamond results in a nonzero command
  status under Patch 2 instead of Patch 1's successful warning-only graph command.
  Test the public exception handler's return value separately from diagnostic text.

All recipes are local, require no settings, and are only exported, so these
experiments need neither downloads nor package builds. Actual assertions will be
selected from behavior observed with difftest.

## Confirmed results

The final difftest run distinguishes both patches with two tests and reports no
validity warnings. The API/error-rendering test passes only Patch 2: Patch 1 has
`graph.error == False`; Patch 2's error formats exactly as recorded in the test,
and Cli.exception_exit_error returns 1. These three targets share one integration
test to avoid repeating the same unresolved-conflict scenario across tests.
The CLI profile-override test passes only Patch 1: its output contains
`There are options conflicts in the dependency graph`, while Patch 2's does not.
Both commands succeed in this profile-resolved case. The baseline passes neither
test, consistent with lacking both the new fatal error and the new risk warning.
