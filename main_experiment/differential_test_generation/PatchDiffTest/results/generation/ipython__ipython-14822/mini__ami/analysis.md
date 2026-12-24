# Patch behavior analysis

Patch 1 selects the indentation of the first nonblank, noncomment line.
Patch 2 selects the shortest indentation among all nonblank lines, including
comments, and returns unchanged if any such line has no indentation. Both remove
only the selected literal whitespace prefix from lines that have that prefix.
Neither patch is assumed correct.

Behavioral differences and revealing inputs:

1. An unindented comment preceding indented code is ignored by Patch 1 but
   prevents dedenting in Patch 2. `leading_indent` on
   `["# header\n", "    value = 1\n"]` reveals this directly.
   `TransformerManager.check_complete` uses this cleanup too: the cell
   `"# header\n    value = 1\n"` should distinguish a dedented valid assignment
   from an unexpected top-level indent. Actual status values will be checked
   with difftest before finalizing assertions.
2. When a later code line has a shorter indent than the first code line,
   Patch 1 uses the first line's prefix while Patch 2 uses the shorter prefix.
   `leading_indent` on `["    first = 1\n", "  second = 2\n"]` reveals this.
   `TransformerManager.transform_cell` runs the same cleanup and returns the
   transformed text, so the corresponding cell reveals the difference without
   executing or compiling the resulting code.
3. With only indented comments (and optional blanks), Patch 1 finds no code and
   leaves the input unchanged, while Patch 2 strips the minimum comment indent.
   `leading_indent` on `["    # first\n", "      # second\n"]` reveals this.

Tests will use only the public functions and a fresh TransformerManager for each
manager test. Expected outputs will be retained only after observation through
execution under the patches. No source inspection or project replacement is
needed.

## Observed validation

`difftest /work/test_diff.py` ran all five tests under both patches. Every test
passed with Patch 1 and failed with Patch 2; no validity warnings were reported.

Observed outputs:
- Header comment plus indented assignment: Patch 1 removes the assignment's
  four spaces; Patch 2 preserves them.
- Shorter later code indent: Patch 1 yields `first = 1\n  second = 2\n`;
  Patch 2 yields `  first = 1\nsecond = 2\n`. This was observed both directly
  and through `transform_cell`.
- Comment-only lines: Patch 1 preserves four and six spaces; Patch 2 reduces
  them to zero and two spaces.
- `check_complete` for the comment-prefixed assignment returns
  `("complete", None)` with Patch 1 and `("invalid", None)` with Patch 2.

All assertions in the final test file therefore use observed Patch 1 outputs.
