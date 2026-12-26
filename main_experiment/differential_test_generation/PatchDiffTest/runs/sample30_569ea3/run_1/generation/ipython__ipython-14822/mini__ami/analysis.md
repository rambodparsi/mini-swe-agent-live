# Behavioral differences to test

Patch 1 selects the whitespace prefix of the first nonblank, noncomment line. Patch 2 selects the shortest indentation prefix across all nonblank lines, including comments, and leaves the input unchanged if any such line is unindented. Both remove only exact matching prefixes.

Candidate input classes:

- An unindented or less-indented leading comment followed by indented code: Patch 1 ignores the comment when selecting indentation; Patch 2 allows it to prevent or reduce dedenting.
- A later code line with less indentation than the first code line: Patch 1 uses the first code line's indentation; Patch 2 uses the smaller indentation (or does no dedenting for an unindented line).
- Comment-only input with indentation: Patch 1 leaves it unchanged; Patch 2 can dedent it.

`leading_indent` exposes these differences directly as returned line lists. `TransformerManager.transform_cell` applies this cleanup and exposes the resulting source text; comment-only cells can also reveal the difference there. `TransformerManager.check_complete` applies the same cleanup before checking Python completeness, so comment-plus-indented-code and decreasing-indentation inputs can produce different validity classifications. An unfinished suite may additionally expose a different suggested indentation. Exact outputs will be observed with difftest before assertions are chosen.

## Observed results and selected coverage

Difftest confirmed the following exact public results:

- For `# comment\n    x = 1\n`, Patch 1 yields `# comment\nx = 1\n` and completeness `('complete', None)`; Patch 2 preserves the source and reports `('invalid', None)`.
- For `    x = 1\n  y = 2\n`, Patch 1 yields `x = 1\n  y = 2\n`, while Patch 2 yields `  x = 1\ny = 2\n`. Both report invalid, so this input is tested only through the line and cell transformers.
- For `    # comment\n`, Patch 1 preserves the source; Patch 2 yields `# comment\n`. Both report complete, so this input is tested only through the transformers.
- For `    x = 1\ny = 2\n`, Patch 1 removes the first line's indentation and reports complete; Patch 2 leaves it indented and reports invalid.
- For `  # comment\n    if True:\n`, both report incomplete, but Patch 1 suggests indentation 4 and Patch 2 suggests 6.

The final tests assert the observed Patch 1 results. Each target has three tests covering distinct input classes or observable effects, without changing project code or inspecting private state.
