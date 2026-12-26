# Patch comparison and test plan

Patch 1 changes SQLFluff join traversal: when a FROM expression contains a
subquery but no direct join, it returns no join clauses instead of collecting
joins belonging to the nested SELECT. This can prevent inner joined tables or
subqueries from being incorrectly treated as outer sources. Inputs should use
an outer SELECT over a derived table whose own SELECT contains a JOIN, and
project named columns or wildcards. An actual outer JOIN should not trigger
this early return. Patch 2 leaves this traversal unchanged.

Patch 2 changes wildcard expansion by visiting subquery sources before table
sources, then sorting by their string representations. Inputs combining a
wildcard from an inferred subquery and a wildcard from a metadata-backed table
with overlapping names may reveal which source supplies the target column.
Patch 1 leaves the source iteration unchanged. A test must not rely on set
iteration order to distinguish this change.

Patch 2 also sorts full column paths lexicographically from target backwards;
Patch 1 sorts only by target and source. A multi-statement input with two paths
to the same target, whose source-name order is opposite to their intermediate
column-name order, should give a deterministic ordering difference, without
relying on ties in the old sort key.

## Target relationships

* runner.py - wrapper: get_column_lineage is a decorated public entry point.
  Calling it evaluates SQL lazily and returns the sorted lineage paths. The
  multi-statement ordering input should expose Patch 2's new sort key.
* runner.py - LineageRunner::_eval: public runner properties and lineage
  methods trigger evaluation, including SELECT extraction and wildcard
  expansion. Use a wildcard SELECT around a derived table containing a join;
  observe column endpoints or source tables, never private evaluation state.
* cli.py - main: column-level command-line output calls print_column_lineage,
  which calls get_column_lineage. The same opposed source/intermediate ordering
  class can be checked through printed output.
* drawing.py - SQLLineageApp::__call__: a POST to /lineage constructs/evaluates
  a runner and serializes lineage. A derived-table JOIN/wildcard input should
  expose altered sources or graph nodes through the JSON response.

These are candidate differences derived from the supplied patches. Runtime
observations will establish exact assertions; unsuitable or nondeterministic
candidates will not become final tests.

## Observed results and final tests

`difftest /work/test_diff.py` confirmed three deterministic distinctions, with
all final tests passing under Patch 1 and failing under Patch 2:

1. `test_wrapper_orders_paths_by_intermediate_column`: for statements moving
   `a.c -> z.c -> final.c` and `y.c -> b.c -> final.c`, Patch 1 returns the
   a/z path first, then the y/b path. Patch 2 returns the y/b path first,
   then a/z. Each old sort key is distinct, so this does not depend on set
   iteration. The decorated public get_column_lineage call covers wrapper.
2. `test_main_resolves_outer_named_column`: the valid SQL
   `insert into dst select x from (select a.x from a join (select x from b) t
   on a.x=t.x) sub` prints only `dst.x <- sub.x <- a.x` under Patch 1.
   Patch 2 additionally prints `dst.x <- t.x <- b.x`, despite the outer
   projection having only one visible derived table. This checks named-column
   resolution, not ordering of the CLI output. All table names in actual
   output have the observed `<default>.` prefix.
3. `test_call_eval_expands_only_projected_subquery_columns`: POST /lineage
   with `insert into dst select * from (select a.x from a join
   (select y from b) t on a.id=t.y) sub` succeeds with HTTP 200 under both
   patches. Patch 1's column graph has just `dst.x` as a target column;
   Patch 2 also has `dst.y`. This checks wildcard expansion rather than
   named-column ambiguity. The request invokes SQLLineageApp.__call__ and
   triggers LineageRunner._eval and wildcard expansion via the public WSGI
   interface, so the same test covers both requested targets. Graph nodes
   are compared as a set, ignoring serialization order and generated edge IDs.

The wildcard-source-precedence change in Patch 2 is not separately asserted:
its comparison with unchanged iteration can depend on which source happens to
be encountered first. The final wildcard test instead uses the deterministic
nested-scope traversal distinction in Patch 1. No final test reads private
state, invokes private methods, replaces project code, or inspects source.
