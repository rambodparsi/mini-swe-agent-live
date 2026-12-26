# Patch comparison

## Semantic comparison

The two supplied patches modify the same function, `list_join_clause`, with identical executable code and comments. The different lengths of the Git index hashes are patch metadata, not runtime behavior.

Both versions:

1. Handle only `from_clause` and `update_statement` segments; other segment types return an empty list.
2. Look for an immediate `from_expression` child.
3. When that child has no immediate `join_clause`, crawl it for a `select_clause` and return an empty list if one exists.
4. Otherwise return the recursively discovered join clauses.

Thus direct joins, nested SELECTs without an outer join, nested SELECTs with an outer join, statements without a from-expression, and other segment types all follow identical paths in both patches. No allowed input can reveal a difference attributable to these changes.

## Target relationships

- `sqllineage/runner.py - LineageRunner::_eval`: evaluation invokes the SQLFluff analyzer and extractors, whose subquery/table discovery reaches `list_join_clause`. The same join-clause results in both patches give no distinguishing evaluation behavior. Public runner operations can trigger evaluation without directly calling this private method.
- `sqllineage/runner.py - wrapper`: decorated public runner operations, including `get_column_lineage`, trigger evaluation, then expose lineage results. Since the underlying modification is identical, neither UPDATE-from inputs nor SELECT/join inputs distinguish the patches.
- `sqllineage/cli.py - main`: SQL supplied with `-e` is analyzed by the runner when table or column lineage is printed. This reaches the same analyzer/extractor path, so no CLI SQL input distinguishes the patches.

## Test decision

There are no semantic differences to test. The test file intentionally contains no tests: adding expected-output regression tests would not satisfy the requirement that each test pass under one patch and fail under the other. The report records this outcome for all three targets.
