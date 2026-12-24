# Patch comparison

The supplied patches make exactly the same executable change to
`sqllineage/core/parser/sqlfluff/utils.py:list_join_clause`. Only the lengths of
the abbreviated object hashes in the diff metadata differ. Those hashes are not
Python code and have no runtime effect.

Both versions perform the same operations:

1. Only process a `from_clause` or `update_statement` segment.
2. Get its first direct `from_expression`, if any.
3. If that expression has no direct `join_clause`, look recursively for a
   `select_clause`. If one exists, return an empty list.
4. Otherwise return all recursively found join clauses. For other segment types,
   return an empty list.

Thus derived-table FROM expressions without a direct join, expressions with a
direct join, expressions without a nested SELECT, update statements, and other
segment types all receive identical handling in the two patches. There is no
input class that exposes a difference between them.

## Target relationships

- `sqllineage/runner.py - LineageRunner::_eval`: Evaluation invokes the analyzer,
  whose SELECT extractor discovers subqueries through `list_subqueries` and
  `list_join_clause`. Nested SELECTs with joins could expose a change relative to
  the base revision, but cannot distinguish these two identical patches. No
  private method needs to be called to reach evaluation: public runner methods
  already trigger it.
- `sqllineage/runner.py - wrapper`: Decorated public runner methods such as
  `get_column_lineage` trigger evaluation through the wrapper. UPDATE extraction
  also uses `list_join_clause` when discovering source tables. Neither SELECT nor
  UPDATE input can differentiate identical implementations downstream.
- `sqllineage/cli.py - main`: SQL provided through the CLI is processed by the
  runner; printing lineage triggers the wrapper, evaluation, and extraction.
  This is the same downstream behavior, so neither SQL input nor CLI options
  distinguish the patches.

## Test decision

No semantic difference exists in the provided changes. Consequently there is no
honest test that passes on one patch and fails on the other. The test module is
intentionally empty; no assertions are invented, no private APIs are accessed,
and no repository implementation is inspected or replaced. Running difftest on
this module records the absence of differentiating tests.
