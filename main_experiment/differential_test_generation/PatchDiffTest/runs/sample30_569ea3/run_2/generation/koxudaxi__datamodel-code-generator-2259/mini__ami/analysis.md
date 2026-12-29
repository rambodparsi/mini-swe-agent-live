# Patch comparison and test plan

## Public call relationships
`JsonSchemaParser.parse()` inherits the target `Parser.parse()` implementation.
With `set_default_enum_member=True`, parsing resolves enum defaults through
`Parser.__set_default_enum_member` and `Enum.find_member`. `generate()` invokes
that parser for JSON Schema input and writes the rendered models. CLI `main()`
invokes `generate()`; `--set-default-enum-member` enables the same behavior.
Tests will use only these public entry points and their rendered output.

## Behavioral differences
1. Patch 1 skips only a `None` default; Patch 2 retains the truthiness guard.
   Hence an integer enum with default 0, a string enum with default "", or a
   boolean enum with default false reaches member lookup only under Patch 1.
   Probe zero via parse(), empty string via generate(), and false via main().
   The distinguishing observable is an enum-member expression rather than a
   primitive default in generated Python.
2. For string input, Patch 1 compares only against repr(value), whereas Patch 2
   also compares the stored field default directly with value. Enum fields
   store string literals as quoted representations. With enum values ["x",
   "'x'"] and default "'x'", Patch 2 can select the earlier member "x": its
   stored representation equals the raw requested default. Patch 1 does not make that raw-string match. In the observed public
   pipeline it leaves the default as the string literal "'x'". Probe this separately through
   each public entry point, examining the selected member in generated output.
3. For non-string input, Patch 1 compares the raw value only, whereas Patch 2
   accepts either repr(value) or value. Ordinary numeric enums store numeric
   defaults, so truthy numeric defaults should not distinguish the patches.
   No separate distinguishing test is planned for that common case.

The initial runs will record actual rendered output before assertions are
chosen. Each final test will assert one observed default-selection behavior,
with no inspection or replacement of project implementation or private state.

## Observed results
The difftest probes showed Patch 1 emitting `Choice.integer_0`, `Choice.field_`,
and `Choice.boolean_False` for the respective falsy defaults. Patch 2 leaves
those defaults as primitives. For the quoted-string input, Patch 2 emits
`Choice.x` through all three entry points; Patch 1 leaves the quoted string
literal as the default. Final assertions check only these observed rendered
default expressions, avoiding unrelated formatting and headers.
