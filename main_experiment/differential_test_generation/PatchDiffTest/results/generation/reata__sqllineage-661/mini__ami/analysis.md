# Initial behavioral analysis

Patch 1 changes SQLFluff join discovery. If a FROM expression contains a nested SELECT but no immediate JOIN, its nested JOIN clauses are no longer returned as joins of the enclosing query. Patch 2 retains the original traversal. A SELECT from a derived table whose SELECT joins two tables should reveal whether a nested joined table leaks into outer source-table or column resolution. This is observable through lazy evaluation by runner properties/get_column_lineage, CLI output, and the WSGI /lineage response.

Patch 2 separately sorts full column paths from destination back to source. Patch 1 sorts only destination and source. Paths sharing both endpoints but using different intermediate columns are the distinguishing input class. However, an assertion about Patch 1's tie order must not depend on set iteration; only a deterministic observable distinction is suitable for a final test.

Patch 2 also prioritizes subquery wildcard sources over table wildcard sources, then sorts by string. Patch 1 retains the original iteration. A wildcard query joining a derived table and a metadata-backed table with overlapping column names may expose a difference in inferred column edges. As with ordering, a final test must be stable rather than relying on arbitrary iteration order.

## Entry point relationships and proposed inputs

* `runner.py - wrapper`: a call to public `get_column_lineage` first evaluates the SQL and then returns paths. Probe derived-table joins and full-path sorting inputs.
* `runner.py - LineageRunner::_eval`: public runner properties and lineage calls trigger evaluation, which invokes the analyzer and wildcard expansion. Probe an outer `SELECT *` over an inner join, and overlapping wildcard sources if suitable public metadata setup is available.
* `cli.py - main`: `-e SQL -l column` prints paths obtained through `get_column_lineage`; ordinary table output also triggers evaluation. Probe nested joins and explicit column resolution without mocking project code.
* `drawing.py - SQLLineageApp::__call__`: a WSGI POST to `/lineage` builds/evaluates a runner and returns graph data and verbose lineage. Probe a nested joined derived table, including a wildcard projection, and assert response content rather than private graph state.

These are hypotheses from the supplied patches. Concrete expected values and final inputs will be recorded after observing both versions.

## Observed differences and selected tests

Experiments used the public `LineageRunner`, `DummyMetaDataProvider`, CLI `main`, and exported WSGI `app`, with each repository selected on the Python import path. The final suite will also be run by `difftest`.

1. **Metadata-backed outer wildcard expansion** (`test_wrapper_eval_metadata_does_not_expand_inner_join_table`). Input: `insert into dst select * from (select a.x from a join b on a.id=b.id) sq`, metadata `<default>.a: [x,id]`, `<default>.b: [y,id]`. Patch 1 returns only `a.x -> sq.x -> dst.x`. Patch 2 additionally returns direct `b.id -> dst.id` and `b.y -> dst.y`. The public decorated lineage call exercises both `wrapper` and `_eval`, including wildcard expansion; no private method is called.
2. **Unresolved wildcard path bypass** (`test_main_preserves_derived_wildcard_boundary`). Input: the same nested join structure but with inner `select a.*` and no metadata. Patch 1 prints only `dst.* <- sq.* <- a.*`; Patch 2 also prints `dst.* <- b.*`. This tests an unresolved wildcard's direct path through the CLI, distinct from concrete metadata column expansion.
3. **Nested joined subquery leaks a named projection** (`test_SQLLineageApp__call__keeps_joined_subquery_projection_scoped`). WSGI POST `/lineage` with `insert into dst select * from (select a.x from a join (select b.y from b) bs on a.id=bs.y) sq`. Patch 1's column graph contains target column `dst.x` only; Patch 2 also contains `dst.y` and edge `bs.y -> dst.y`, even though the outer derived table projects only `a.x`. Both responses are `200 OK`. The test compares target-column nodes as a set, avoiding graph-node/edge enumeration order.

These three tests cover different input classes and effects of recursive join leakage: concrete metadata expansion, an unresolved wildcard bypass, and a named column from an additional nested subquery. All comparisons ignore unordered traversal details.

## Differences deliberately not used as test oracles

The full-path sort in Patch 2 is semantically distinct from endpoint-only sorting, but Patch 1's tie order is not an appropriate deterministic oracle. The wildcard precedence difference was also observed: with `tab` metadata containing `[x,z]` and a joined subquery projecting `src.x,src.y`, Patch 1 sometimes attributes `dst.x` to `tab.x` and sometimes to `src.x` as the hash seed changes; Patch 2 consistently chooses `src.x`. This case is excluded because a test must not depend on set iteration. The final tests instead have stable expected path/node sets in both patches.

## Final validation

`difftest /work/test_diff.py` reports all three tests passing with Patch 1 and failing with Patch 2 (and the base revision). It reports no validity warnings. A second `difftest` run with `PYTHONHASHSEED=2` produces the same three distinguishing outcomes. Tests use only public interface calls, supplied SQL inputs and public metadata configuration; they do not inspect implementation code, access private state, or replace project code.
