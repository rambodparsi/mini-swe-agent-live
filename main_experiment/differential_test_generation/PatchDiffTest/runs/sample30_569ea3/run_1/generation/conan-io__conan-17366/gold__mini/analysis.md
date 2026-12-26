# Behavioral analysis

The diamond used below is app -> left -> common and app -> right -> common.
Left requests common:shared=False; right requests common:shared=True. Traversal
encounters left first, so common initially has shared=False.

* Patch 1 stores the discrepancy and permits graph completion. When Cli.run
  reaches print_graph_basic, the printer emits the new risk warning.
* Patch 2 stores the discrepancy and raises GraphOptionsConflictError while
  expanding the second common requirement. Its string names common, the
  conflicting option and its selected value, and right's requested value.
  GraphAPI.load_graph_consumer exposes the graph failure. Cli.run and
  Cli.exception_exit_error propagate/render that failure instead of allowing
  the normal warning-only command to complete.
* With an explicit profile option common/*:shared=False, Patch 2 merges the
  profile override before comparing values, so the right recipe request no
  longer constitutes a conflict. Patch 1 still records the recipe discrepancy
  and prints its risk warning. This is a distinct input class from an
  unresolved diamond.

Planned public-interface coverage:
1. GraphAPI.load_graph_consumer on the unoverridden diamond: inspect the public
   graph error and its str() representation (GraphOptionsConflictError.__str__).
2. Cli.run, exercised by TestClient.run('graph info app ...'), on the
   profile-overridden diamond: distinguish the risk warning from no warning.
3. Cli.exception_exit_error on the graph error from the unresolved diamond:
   distinguish the rendered fatal diagnostic from the nonfatal graph.

No project code will be mocked, inspected or modified. Recipes and profiles
are ordinary public inputs, exports are local, and no network is needed.

## Observed results and final coverage

`difftest /work/test_diff.py` confirms that all three final tests pass with
Patch 2 and fail with Patch 1; no validity warnings were emitted.

* `test_load_graph_consumer_and_str_reports_option_conflict`: the public
  GraphAPI result has error=False under Patch 1. Under Patch 2, str(graph.error)
  is exactly `Option conflict: common/1.0:shared=False, but right/1.0 requires
  shared=True. Define consistent dependency options in the recipes or profile.`
  This covers both load_graph_consumer and GraphOptionsConflictError.__str__.
* `test_run_profile_override_suppresses_conflict_warning`: with
  common/*:shared=False, graph info succeeds under both patches. Only Patch 1
  prints `There are options conflicts in the dependency graph`. This covers
  Cli.run through print_graph_basic and the profile-precedence difference.
* `test_exception_exit_error_renders_reversed_diamond`: reversing the root
  requirement order selects True first. Patch 2 exits unsuccessfully and
  renders the ERROR diagnostic naming left's requested False; Patch 1 succeeds
  instead. TestClient's normal CLI error handling reaches exception_exit_error.
  This checks the user-facing error path and order-sensitive diagnostic rather
  than merely repeating the graph API's returned error check.

An exploratory direct-consumer input did not produce a conflict, and was not
retained. Tests use only locally exported recipes and default test profiles.
