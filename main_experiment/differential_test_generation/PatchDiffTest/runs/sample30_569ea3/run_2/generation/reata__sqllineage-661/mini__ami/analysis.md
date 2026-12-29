# Behavioral analysis before tests

Patch 1 changes SQLFluff join traversal. A FROM expression with a nested SELECT but no immediate join now suppresses recursive join discovery. Patch 2 retains the old traversal. Thus an outer SELECT over a derived table whose inner query has a JOIN can incorrectly acquire inner tables/columns under Patch 2. Inputs with unqualified outer columns, nested JOINs, and wildcards should expose this via public LineageRunner results, CLI column output, and the WSGI lineage response. An outer top-level JOIN is a control class where Patch 1's early return does not apply.

Patch 2 additionally orders wildcard source processing: derived-query columns precede physical-table metadata, with a string tie-breaker. Patch 1 retains unordered source processing. An input combining derived and physical sources with identically named wildcard columns may expose different attribution when metadata is supplied. A reliable test must not depend on set iteration order, so this needs empirical validation before use.

Patch 2 also orders complete lineage paths from target back to source; Patch 1 orders only endpoints. Paths with the same target but distinct intermediate columns and sources can reveal a deterministic difference when intermediate-name ordering opposes source-name ordering. Paths with identical endpoints should not be used to assert Patch 1's set-dependent order.

Target relationships:
- runner.wrapper is reached through decorated public methods such as get_column_lineage; it triggers lazy evaluation and returns the now differently ordered paths.
- LineageRunner._eval must be exercised indirectly through public properties/methods. It invokes the SQLFluff extractor, join traversal, and wildcard expansion; derived-table wildcard queries should reveal propagated differences.
- cli.main with `-l column` prints get_column_lineage paths, exposing ordering or nested-join attribution.
- SQLLineageApp.__call__ accepts a WSGI POST /lineage request; its returned graph and verbose output expose lazy evaluation and wildcard expansion without accessing internals.

Tests will assert only outputs actually observed under a patch. Probe results and any narrower conclusions will be appended below.

## Observations and final coverage

Public-interface probes under `difftest` confirmed:

1. For a UNION-derived column with paths `z.a -> aa.val -> sub.c -> dest.c` and `a.a -> zz.val -> sub.c -> dest.c`, Patch 1 returns the `a.a` path first and Patch 2 returns the `z.a` path first. Endpoints differ, so neither version relies on a set-order tie. `test_wrapper_orders_intermediate_columns_before_sources` asserts the Patch 2 order.
2. For `insert into dest select b from (select x.a from x join y on x.id=y.id) sub`, the CLI prints `dest.b <- sub.b` (with the default schema on dest) under Patch 1, but `dest.b <- b` under Patch 2. `test_main_resolves_missing_outer_column_to_subquery` asserts the Patch 1 text.
3. For an outer wildcard over `(select x.a, y.b from x join y on x.id=y.id) sub`, the WSGI column graph has exactly six column nodes under Patch 1. Patch 2 has an additional `<default>.y.*` node. `test___call___eval_nested_join_wildcard_scope` asserts the Patch 1 node set. This single integration test covers both SQLLineageApp.__call__ and LineageRunner._eval: POST /lineage evaluates the runner and expands the wildcard. It avoids repeating this same behavioral difference in a separate runner test.

The WSGI test uses the configured public `app` instance, as in the supplied example; a new SQLLineageApp instance has no registered /lineage route. All assertions use previously observed outputs. No project implementation is replaced or inspected, no private method is called, and graph nodes are compared as a set to remove serialization-order dependence. The wildcard-priority change is not separately tested because the initial competing-subquery probe did not distinguish Patch 1 from Patch 2 reliably; the selected wildcard input distinguishes their join-scope behavior instead.
