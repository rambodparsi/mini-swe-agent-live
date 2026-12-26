# Behavioral analysis before tests

Patch 1 changes SQLFluff join discovery. For a FROM expression containing a
subquery but no direct join, it returns no joins instead of recursively treating
joins inside that subquery as outer joins. Nested joined derived tables (including
nested wildcard projections and joins with USING) are candidate distinguishing
inputs. Public runner properties and get_column_lineage trigger the lazy wrapper
and _eval; CLI main and POST /lineage also trigger these operations.

Patch 2 leaves that traversal unchanged. It instead sorts wildcard sources so
inferred subquery columns are expanded before metadata table columns, then sorts
column-lineage paths lexicographically from target back to source. For wildcard
collisions between a derived table and a metadata-backed table, expansion can
therefore retain different column origins. Metadata providers and SQL containing
SELECT * over such sources should expose this through get_column_lineage and
WSGI /lineage's column graph. Ordering differences need paths with identical
source and target but distinct intermediate columns. Since the old sort leaves
ties dependent on graph/set iteration, tests must not rely on an incidental tie
order.

Target relationships:
* runner.wrapper: calling get_column_lineage publicly invokes lazy evaluation,
  then the changed path sort. Nested join queries can also expose Patch 1.
* LineageRunner._eval: trigger through public source_tables/get_column_lineage,
  never call the private method. Evaluation invokes parser wildcard expansion.
* cli.main: invoke with -e SQL -l column; printed paths reflect parser and sorting.
* SQLLineageApp.__call__: invoke as a WSGI callable with POST /lineage, then
  inspect returned JSON, which reflects evaluated lineage and expanded columns.

The following probes will establish concrete outputs before final assertions.
Each final test will use a distinct input class and deterministic observations.

# Observed differences and final coverage

1. Deterministic path ordering: INSERT into dst from a UNION-derived table with
   paths zsrc.x -> a.val -> s.val -> dst.val and asrc.x -> z.val -> s.val -> dst.val.
   Patch 1 returns asrc first; Patch 2 returns zsrc first. Both sorting keys
   distinguish these paths, so this observation does not rely on set iteration.
   `test_wrapper_orders_paths_by_intermediate_columns` asserts Patch 2's result.

2. Column-parent resolution: CLI with INSERT INTO dst SELECT id FROM
   (SELECT * FROM a JOIN b USING(id)) s prints `dst.id <- s.id` (with default
   schema on dst) under Patch 1, versus `dst.id <- id` under Patch 2. The inner
   join's accidental inclusion at the outer level changes parent resolution.
   `test_main_resolves_column_above_nested_using_join` asserts Patch 1's result.

3. Wildcard leakage: POST /lineage for INSERT INTO dst SELECT * FROM
   (SELECT a.id, b.val FROM a JOIN b ON a.id=b.id) s returns six column nodes
   under Patch 1, but adds `<default>.b.*` under Patch 2. The WSGI endpoint
   triggers the runner wrapper and private evaluation indirectly, including
   expand_wildcard. `test___call___and__eval_expand_only_derived_columns` checks
   the order-independent node set and covers both __call__ and _eval. This is
   different from the CLI's unqualified explicit-column parent resolution.

Additional probes confirmed the wildcard-priority change with a schema-qualified
DummyMetaDataProvider and colliding id columns. However, the old implementation's
winner varied between runs. No final test relies on that unsorted ordering.
All final assertions were first observed in probes under the indicated patch.
No project code was replaced or inspected, and no private API is used by tests.
