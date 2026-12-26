# Behavioral analysis

Patch 1 chooses the shortest indentation string among nonblank lines. It removes that whole string only from lines that begin with it. Patch 2 uses textwrap.dedent, which instead removes the common whitespace prefix (tabs and spaces remain distinct), normalizes whitespace-only lines, and then splits the joined text back into lines.

## leading_indent
- Incompatible tab/space prefixes: with `['\tvalue = 1\n', '    other = 2\n']`, Patch 1 strips the tab from the first line only; Patch 2 finds no common prefix and preserves both indents.
- Whitespace-only lines: with `['    value = 1\n', '  \n']`, Patch 1 leaves the short blank line untouched, while Patch 2 reduces it to a newline.
- More generally, joining and splitting can normalize line boundaries; tests will use ordinary newline-delimited input rather than rely on unusual line fragments.

## TransformerManager.check_complete
The default cleanup pipeline invokes leading_indent before checking Python syntax and computing completeness. For `\tif True:\n    pass\n`, Patch 1 removes the initial tab, producing a valid complete compound statement; Patch 2 leaves the top-level indentation, causing invalid syntax. Probe the exact returned status and indentation before asserting them.

## TransformerManager.transform_cell
The cleanup pipeline invokes leading_indent before subsequent input transformations and reconstruction of the cell.
- Mixed prefixes (`\tvalue = 1\n    other = 2\n`) expose shortest-prefix versus common-prefix removal in the returned source.
- Whitespace-only lines inside an indented triple-quoted literal expose dedent's normalization as an observable change to literal content. Use `    text = """start\n  \n    end"""\n`; inspect the returned source and assert the observed value.

Each test will use a fresh manager where needed, and only public entry points. Expected results will be recorded from difftest runs, not assumed to identify either patch as correct.

## Observed results

Probed all five inputs with difftest before writing final value assertions:
- leading_indent mixed prefixes: Patch 1 returns `['value = 1\n', '    other = 2\n']`; Patch 2 retains the first tab.
- leading_indent blank line: Patch 1 preserves `'  \n'`; Patch 2 returns `'\n'` for that line.
- check_complete suite: Patch 1 returns `('complete', None)`; Patch 2 returns `('invalid', None)`.
- transform_cell mixed prefixes: Patch 1 returns `'value = 1\n    other = 2\n'`; Patch 2 raises during tokenization at line 2.
- transform_cell triple-quoted literal: Patch 1 preserves two spaces on the interior blank line; Patch 2 removes them.

The final tests assert the observed Patch 1 behavior, without treating it as a correctness specification. The two tests for each of leading_indent and transform_cell cover distinct input classes: incompatible nonblank indentation versus whitespace-only lines. The check_complete test separately demonstrates the downstream syntax-status effect.
