# Behavioral differences and test inputs

Patch 1 takes the exact indentation prefix from the first nonblank,
non-comment line and removes it only from lines sharing that prefix.
Patch 2 uses textwrap.dedent over the joined input: all nonblank lines,
including comments, contribute to the common whitespace prefix, and
whitespace-only lines are normalized.

The public manager methods both reach leading_indent through their normal
cleanup transformations. check_complete exposes the resulting parser status;
transform_cell exposes the transformed source.

Planned distinguishing cases:

* leading_indent: an indented assignment followed by a whitespace-only line
  whose whitespace does not share the assignment's prefix. Patch 1 retains
  that whitespace; Patch 2 normalizes the blank line to a newline.
* TransformerManager.check_complete: an unindented comment followed by an
  indented assignment. Patch 1 ignores the comment when choosing indentation;
  Patch 2 lets the comment prevent dedenting. This should distinguish a
  complete cell from an unexpected-indentation error.
* TransformerManager.transform_cell: a parenthesized expression whose outer
  lines start with a tab, but whose continuation uses spaces. Patch 1 removes
  the tab prefix from the outer lines; Patch 2 finds no common whitespace
  prefix and preserves the indentation. This tests exact-prefix removal
  versus common-margin removal with mixed whitespace.

Concrete return values will be recorded using difftest before assertions are
written. These cases use only public functions, with no project replacement
or source inspection.

## Observed results

The exploratory difftest run returned the following values:

| Interface | Patch 1 | Patch 2 |
| --- | --- | --- |
| leading_indent | `['x = 1\n', ' \t \n']` | `['x = 1\n', '\n']` |
| check_complete | `('complete', None)` | `('invalid', None)` |
| transform_cell | `'value = (\n    1\n)\n'` | `'\tvalue = (\n    1\n\t)\n'` |

The final tests assert the observed Patch 1 results. Each isolates a different
behavior: blank-line normalization, comments participating in indentation,
and incompatible tab/space prefixes on continuation lines.
