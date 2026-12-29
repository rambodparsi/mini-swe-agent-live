# Patch comparison and test plan

Patch 1 chooses the exact whitespace prefix of the first nonblank,
noncomment line. It removes that whole prefix only from lines that start
with it. If there is no code line, it returns the input unchanged.
Patch 2 joins the lines and applies textwrap.dedent, which computes a
common whitespace prefix across all nonblank lines (including comments),
normalizes whitespace-only lines, and splits the result back into lines.
Neither behavior is assumed correct.

The public leading_indent function exposes these differences directly.
TransformerManager.check_complete and TransformerManager.transform_cell
both run leading_indent as a cleanup transform, so changes can affect
compilability/completeness and returned cell text respectively. Tests will
use ordinary Python cells without prompts or special syntax, to isolate
cleanup behavior.

Distinct candidate inputs for each target:

1. leading_indent: a list containing only spaces/tabs and newlines. Patch 1
   leaves it unchanged because there is no code line; Patch 2 normalizes
   whitespace-only lines to empty lines. This tests blank-line handling,
   independently of indentation selection.
2. TransformerManager.check_complete: an unindented comment followed by
   an indented assignment. Patch 1 ignores the comment when choosing the
   prefix, making the assignment top-level; Patch 2 includes the comment
   in its common-prefix calculation and retains the unexpected indent.
   This should distinguish complete from invalid input. Actual status and
   indentation metadata will be measured before assertions are written.
3. TransformerManager.transform_cell: a first assignment indented four
   spaces followed by an assignment indented two spaces. Patch 1 removes
   four spaces only from the first line; Patch 2 removes the two-space
   common prefix from both. This isolates first-line versus minimum-common
   indentation without any comments or blank lines. Returned text will be
   measured before assertions are written.

Other semantic differences include comment-only inputs (unchanged by
Patch 1, possibly dedented by Patch 2), mixed tab/space prefixes, and
joining/resplitting line-list elements. These do not require additional
tests to establish that the patches differ on all requested targets.

## Observed results

Diagnostic runs through difftest confirmed all three candidate differences:

- leading_indent returned ['   \n', '\t\n'] with Patch 1 and
  ['\n', '\n'] with Patch 2.
- check_complete returned ('complete', None) with Patch 1 and
  ('invalid', None) with Patch 2.
- transform_cell returned 'x = 1\n  y = 2\n' with Patch 1 and
  '  x = 1\ny = 2\n' with Patch 2.

The final assertions use these observed Patch 1 results. Each test covers
a distinct difference and uses only the requested public functions.
