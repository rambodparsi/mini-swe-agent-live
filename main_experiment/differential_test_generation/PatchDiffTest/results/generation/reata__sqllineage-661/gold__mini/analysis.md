# Behavioral analysis

Patch 1 changes SQLFluff's join discovery: when a FROM expression contains a
subquery but no immediate join, it no longer traverses the inner query's joins
as though they belonged to the outer query. Patch 2 leaves that traversal intact.
A SELECT * from a derived table whose SELECT contains a JOIN should reveal
incorrectly included inner sources/columns in Patch 2. Explicit projections
and additional nesting will help isolate when that difference propagates.

Patch 2 separately changes wildcard expansion: derived-table wildcard sources
are processed before physical-table wildcard sources (and each group is sorted).
For overlapping column names supplied by both metadata and an inferred subquery,
this may change which columns/edges survive deduplication. Inputs joining a
physical table to a derived table with overlapping names can expose this.

Patch 2 also sorts complete lineage paths lexicographically from target back to
source, whereas Patch 1 sorts by only the two endpoints. Paths with the same
endpoints and different intermediate columns can differ in presentation order.
An endpoint tie alone is not a deterministic differentiator, because Patch 1's
order may depend on a set's iteration order. A deterministic test must not rely
on that order.

Public-interface reachability:
* runner.wrapper is invoked by get_column_lineage and other lazy public runner
  methods; get_column_lineage exposes both graph contents and path ordering.
* LineageRunner._eval is reached through those same lazy public methods; no test
  should call it directly. Nested wildcard SELECTs exercise expand_wildcard.
* cli.main with -e SQL -l column evaluates the runner and prints lineage paths.
* SQLLineageApp.__call__ handles POST /lineage, evaluating the same runner and
  returning the graph as JSON. Nested joins or competing wildcard sources should
  be visible in its column graph.

These are hypotheses from the supplied diffs. Probe observations and final test
input choices will be recorded below before the final test file is written.

## Observations from difftest and selected tests

All observations below were obtained with temporary probes run by `difftest`.

1. **Full-path ordering (wrapper/get_column_lineage).**
   Input: `insert into tgt select x from (select x from z) aa union all
   select x from (select x from a) zz`.
   Patch 1 returns the `a.x -> zz.x -> tgt.x` path first; Patch 2 returns
   `z.x -> aa.x -> tgt.x` first. The endpoints differ, so this does not depend
   on ties or set iteration. `test_wrapper_get_column_lineage_path_order`
   asserts Patch 2's observed complete result.

2. **Unresolved wildcard gains an extra edge (_eval/expand_wildcard).**
   Input: `insert into tgt select * from (select * from a join b using (id)) sub`.
   Patch 1 has exactly two paths, each through `sub.*`. Patch 2 additionally
   has `b.* -> tgt.*`, bypassing `sub.*`. The test triggers lazy evaluation
   through public get_column_lineage and compares an unordered set of paths.
   `test_runner__eval_unresolved_wildcard_paths` asserts Patch 1's result.

3. **Explicit column gets a shortcut path (CLI main).**
   Input: `insert into tgt select name from (select a.id, bb.name from a join
   (select name from b) bb on a.id=bb.name) sub`.
   Patch 1 prints one path through both `sub.name` and `bb.name`. Patch 2 prints
   that path and an additional path skipping `sub.name`. This is not a wildcard
   test: it exercises the effect of discovering the nested join-side subquery
   at the wrong scope. `test_main_nested_join_subquery_column` asserts the
   exact single output line observed with Patch 1.

4. **Resolved wildcard leaves an isolated graph node (WSGI __call__).**
   POST /lineage with SQL `insert into tgt select * from (select a.id, b.name
   from a join b on a.id=b.id) sub` returns HTTP 200 in both versions. The
   column graph has ten nodes under Patch 1. Patch 2 has those same nodes plus
   `<default>.b.*`. This differs from case 2: all projected target columns are
   resolved, and the extra wildcard is isolated rather than connected to tgt.
   `test_app__call__resolved_wildcard_nodes` compares the node set observed
   under Patch 1. The set comparison ignores graph serialization order.

Qualified `sub.*` and a simple explicitly selected column from a nested join
without a join-side subquery produced identical paths in the probes; they were
not selected as distinguishing tests.

The separate wildcard-source ordering modification in Patch 2 has the
potential collision behavior described above, but Patch 1's original source
iteration is unordered. No assertion based on an assumed iteration order is
included. The four tests above distinguish the patches without relying on
metadata collisions or nondeterministic iteration.

The tests never access the evaluation method or holder internals directly.
They use get_column_lineage, CLI main, and the public WSGI callable. No project
code is replaced, and no source inspection is performed by the tests.
