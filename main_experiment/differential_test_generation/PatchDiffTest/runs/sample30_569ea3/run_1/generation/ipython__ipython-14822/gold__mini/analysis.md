# Behavioral differences

Patch 1 chooses the exact leading whitespace of the first nonblank,
noncomment line. It removes that prefix only from lines that start with it.
Patch 2 joins the lines and applies textwrap.dedent, which chooses a common
margin across all nonblank lines, including comments, and normalizes
whitespace-only lines.

The tests will exercise these differences through public interfaces only:

1. An unindented comment before an indented assignment: Patch 1 ignores the
   comment when choosing the prefix and unindents the assignment. Patch 2's
   common margin is empty because of the comment, so it preserves the code's
   indentation. Inputs: ['# heading\n', '    value = 1\n'] for leading_indent,
   or the joined cell for the manager methods. transform_cell exposes the
   different transformed text; check_complete can distinguish valid top-level
   code from unexpected indentation.
2. An indented assignment followed by an unindented assignment: Patch 1 strips
   the first line's prefix and leaves the second alone. Patch 2 finds no common
   margin and preserves both. Inputs: ['    first = 1\n', 'second = 2\n'] or
   the joined cell. This is independent of comment handling and should also
   distinguish both manager interfaces.
3. Whitespace-only input: Patch 1 returns it unchanged because there is no
   code line. Patch 2 normalizes whitespace-only lines to bare line endings.
   Input: ['    \n', '\t\n'] for leading_indent. Test this directly rather than
   duplicate the managers' independent leading-empty-line cleanup behavior.

TransformerManager.transform_cell and TransformerManager.check_complete both
reach leading_indent through their cleanup transforms, as shown in the supplied
call traces. Each test will use a fresh manager. Exact outputs and completion
statuses will be observed using difftest before writing final assertions.

# Observed results

The difftest observation probes confirmed:

| Input class | Interface | Patch 1 | Patch 2 |
| --- | --- | --- | --- |
| Leading comment | leading_indent | assignment unindented | assignment retains four spaces |
| Leading comment | check_complete | ('complete', None) | ('invalid', None) |
| Leading comment | transform_cell | '# heading\nvalue = 1\n' | '# heading\n    value = 1\n' |
| Uneven assignments | leading_indent | both assignments unindented | first retains four spaces |
| Uneven assignments | check_complete | ('complete', None) | ('invalid', None) |
| Uneven assignments | transform_cell | 'first = 1\nsecond = 2\n' | '    first = 1\nsecond = 2\n' |
| Whitespace only | leading_indent | ['    \n', '\t\n'] | ['\n', '\n'] |

The final tests assert the observed Patch 1 values for the two code-containing
input classes and the observed Patch 2 value for whitespace-only input.
