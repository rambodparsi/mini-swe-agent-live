# Behavioral differences between the patches

Patch 1 chooses the indentation of the first nonblank, noncomment line. It
removes that exact prefix from every line that has it. If there is no code
line, it leaves the input unchanged.

Patch 2 includes comment lines when choosing indentation. It returns the
input unchanged if any nonblank line is unindented; otherwise it chooses the
shortest indentation prefix across all nonblank lines. Removal still requires
an exact prefix match, so tabs and spaces are not interchangeable.

Inputs that expose these differences:

* An unindented comment followed by indented code: Patch 1 removes the code's
  indentation; Patch 2 does nothing because the comment is unindented.
* A cell containing only indented comments: Patch 1 leaves it unchanged;
  Patch 2 removes the shortest comment indentation.
* A first code line indented farther than a later nonblank line: Patch 1
  removes the first code line's prefix where present; Patch 2 uses the later,
  shorter prefix. This also applies when the shorter line is a comment.

## Target relationships and planned observations

`leading_indent` directly exposes all three selection rules through its returned
list of lines. Probe unindented leading comments, comment-only input, and code
whose later line is less indented.

`TransformerManager.check_complete` applies cleanup transforms including
`leading_indent` before checking tokens and compilation. An unindented leading
comment followed by an indented assignment should separate valid dedented code
from an unexpected indent. A cell whose first code line has more indentation
than a later code line can instead produce an invalid dedent under Patch 1
and an unexpected indent under Patch 2; both may collapse to the same public
status, so only observed differences in status/indent will be tested. An
indented suite with a less-indented comment is another candidate: Patch 1 can
normalize the suite while Patch 2 retains a top-level indent.

`TransformerManager.transform_cell` applies the same cleanup transform and
returns transformed source. Unlike completeness checks, it can expose exact
whitespace differences, including comment-only cells and first-line versus
minimum indentation. Tests will use only public calls with ordinary cell
strings/lists and no project replacements or source inspection.

## Observed results and selected coverage

Direct public-interface probes were run with each patched repository on
`PYTHONPATH` before writing assertions. They confirmed:

* `# comment\n    x = 1\n`: Patch 1 removes four spaces and reports
  `('complete', None)`; Patch 2 preserves them and reports `('invalid', None)`.
* `    # first\n      # second\n`: Patch 1 preserves both comment indents;
  Patch 2 returns `# first\n  # second\n`. Both report complete, so no
  completeness test is useful for this case.
* `    x = 1\n  y = 2\n`: Patch 1 returns
  `x = 1\n  y = 2\n`; Patch 2 returns `  x = 1\ny = 2\n`.
  Both report invalid, so this case is tested only for returned whitespace.
* `# header\n    if True:\n`: both report incomplete, but the suggested
  indentation is 4 under Patch 1 and 8 under Patch 2. This covers indentation
  suggestions separately from the complete/invalid status distinction.

The final tests assert the observed Patch 1 results. There are three direct
`leading_indent` tests (ignored leading comment, no code at all, later smaller
code indent), two completeness tests (status and indentation suggestion), and
two cell-transformation tests (comment-only preservation and unequal code
indentation). These exercise each target without relying on private state,
source inspection, execution of transformed user code, or mocked project code.
