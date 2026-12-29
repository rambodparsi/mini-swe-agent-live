# Behavioral analysis before tests

Patch 1 changes sqlfluff's join traversal: when a FROM expression contains a
SELECT but no immediate JOIN, nested JOINs are no longer reported as joins of
the outer query. Patch 2 retains recursive traversal. Candidate distinguishing
inputs are INSERT/SELECT statements whose only FROM item is a subquery with a
JOIN (especially JOIN USING and wildcard projections). These can be observed
through CLI output and the drawing application's POST /lineage response.

Patch 2 independently orders wildcard sources, placing inferred subquery columns
before metadata-backed table columns, then sorting by string. Patch 1 retains
set iteration order. Inputs combining a subquery and a metadata-backed table
with duplicate column names may expose different lineage edges after evaluation.
A deterministic test must not rely on incidental set order; an input where the
join traversal itself changes wildcard inference is another candidate for the
public runner properties that trigger _eval.

Patch 2 also sorts complete lineage paths target-to-source instead of sorting
only target and source endpoints. A UNION of two explicitly named CTEs, with
CTE-name order opposite to source-table-name order, can reveal this without
relying on ties or set iteration. Calling get_column_lineage through its public
wrapper exposes this directly; the CLI's column output also exposes this order.

Target relationships:
- wrapper: public get_column_lineage lazily evaluates then returns sorted paths.
- _eval: public runner properties/get_column_lineage trigger evaluation, including
  wildcard expansion; no direct call to the private method is needed.
- main: column-level CLI output calls get_column_lineage; table-level output also
  triggers parsing and therefore nested-join discovery.
- SQLLineageApp.__call__: a WSGI POST /lineage evaluates a runner and serializes
  graph data, exposing nested-join and wildcard-expansion effects.

The actual inputs, expected values, and any limitations will be recorded after
running public-interface probes under both patches.

## Observed results and final coverage

Public-interface probes run with difftest established these exact differences:

1. `WITH aa AS (SELECT v FROM zsrc), zz AS (SELECT v FROM asrc) INSERT INTO dst
   SELECT v FROM aa UNION ALL SELECT v FROM zz`: Patch 1 returns the asrc/zz
   path first; Patch 2 returns the zsrc/aa path first. Both paths terminate at
   dst.v. `test_wrapper_sorts_paths_from_target_to_source` asserts Patch 2's
   full path ordering. Neither version has equal sort keys for these paths.
2. `INSERT INTO dst SELECT * FROM (SELECT f.a FROM foo f JOIN (SELECT b FROM
   bar) j ON f.a=j.b) sub`: Patch 1 yields only dst.a; Patch 2 also yields dst.b
   via bar.b and j.b, despite b not being projected by sub. The public runner
   call triggers _eval and wildcard expansion. The evaluation test asserts
   Patch 1's destination set, independent of path ordering.
3. `INSERT INTO dst SELECT * FROM (SELECT foo.id, bar.val FROM foo JOIN bar ON
   foo.id = bar.id) sub`: column-level CLI output has two full paths under
   Patch 1. Patch 2 additionally prints the isolated `<default>.bar.*` line.
   The main test asserts Patch 1's observed two output lines. This tests an
   orphan column rather than an additional projected destination.
4. `INSERT INTO dst SELECT * FROM (SELECT * FROM foo JOIN bar USING (id)) sub`:
   WSGI POST /lineage succeeds in both versions. Patch 1's graph has exactly
   bar.* -> sub.*, foo.* -> sub.*, and sub.* -> dst.*. Patch 2 additionally has
   bar.* -> dst.*, bypassing sub. The __call__ test asserts Patch 1's edge set;
   it ignores graph node/edge enumeration order and generated edge IDs.

The final three tests exercise separate consequences of the traversal change:
extra concrete destination projection, an orphan wildcard, and a bypass edge
for an unresolved wildcard. The wildcard-source sorting change itself was not
used as a distinguishing assertion: its contrast with unsorted set traversal
could otherwise introduce hash-order-dependent outcomes. No private APIs,
project-code replacement, or project-source inspection are used by these tests.
