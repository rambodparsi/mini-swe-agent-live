# Behavioral differences to test

The CLI's `--set-default-enum-member` option reaches `Enum.find_member` when replacing a schema default with an enum member reference.

Patch 1 compares the stored default with either `repr(value)` or the value itself. Patch 2 first strips all leading and trailing single and double quotes from both string representations. This makes otherwise distinct enum strings equivalent, and the first matching field wins.

Inputs that should expose this difference through `main`:
- A string enum ordered as `["'x'", "x"]`, with default `"x"`. Patch 2 can choose the quoted member instead of the exact unquoted member.
- A string enum ordered as `["x", "'x'"]`, with default `"'x'"`. Patch 2 can discard meaningful quotes in the requested default and choose the unquoted member.

These are two manifestations of the same quote-collision behavior; the final suite will keep one representative rather than duplicate coverage. Generated model text is public CLI output and can reveal which member was selected.

Patch 2 also assumes every stored field default has a `strip` method, whereas Patch 1 does not. Whether numeric schema enums expose that difference depends on their stored representation; no separate test will be added without an observed difference.

## CLI observations and refined input

The single-quote example did not distinguish the patches: generated single quotes are escaped, and both patches selected `Choice.x`. The revised representative uses `["\"x\"", "x"]` with default `"x"`, testing meaningful double quotes instead. This avoids the escaping that prevented the first candidate from exposing quote stripping.

## Confirmed difference

With enum values `['"x"', 'x']` and default `'x'`, Patch 1 generates `choice: Optional[Choice] = Choice.x`; Patch 2 generates `choice: Optional[Choice] = Choice.field_x_`. The latter member represents the distinct string containing double quotes. The final test checks the observed Patch 1 assignment through the output file written by `main`. It covers the quote-collision difference once, with no dependency on generated timestamps or execution of generated code.
