# Semantic differences

The patch bodies show two different dedentation rules. Patch 1 chooses the shortest indentation string among nonblank lines, then removes that exact string only from lines starting with it. Patch 2 joins the input and uses textwrap.dedent, which removes a shared whitespace prefix rather than choosing a shortest string. It also normalizes whitespace-only lines and reconstructs line boundaries with splitlines(keepends=True).

## leading_indent

- Different whitespace kinds: `['    x = 1\n', '\ty = 2\n']` has no shared whitespace prefix. Patch 1 selects the tab and strips it from the second line; Patch 2 leaves both nonblank lines unchanged. This directly distinguishes shortest indentation from common indentation.
- Whitespace-only lines: `['    x = 1\n', '  \n', '    y = 2\n']` dedents the two statements in both patches. Patch 1 preserves the two-space blank line because it does not start with four spaces; Patch 2 turns it into a bare newline.

## TransformerManager.check_complete

The manager invokes leading_indent during cleanup before checking Python completeness. For `'\tx = 1\n    # comment\n'`, Patch 1 selects and removes the tab, leaving a top-level assignment and an indented comment. This is complete. Patch 2 finds no common indentation, leaving the assignment unexpectedly indented, and reports invalid. The public method outputs have been observed under both patches.

## TransformerManager.transform_cell

The manager invokes leading_indent during cell cleanup, and the returned cell exposes its whitespace changes. The mixed tab/spaces statement input above yields different indentation of the second statement. The whitespace-only-line input yields different blank-line contents. These are distinct observable transformation behaviors, even though both use the same cleanup entry point. All expected outputs used in tests were observed by importing and calling the public interfaces under the corresponding patch.
