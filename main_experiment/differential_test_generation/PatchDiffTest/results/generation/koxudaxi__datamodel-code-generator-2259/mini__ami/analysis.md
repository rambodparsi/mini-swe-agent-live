# Patch comparison

All three targets reach Parser's default-enum-member conversion when
`set_default_enum_member` is enabled. Parser.parse does so directly; generate
constructs and runs a parser; main passes the CLI option through generate.

Patch 1 skips only None defaults. Patch 2 retains the original truthiness
check and skips all falsy defaults. Thus a numeric enum default of 0, a
boolean enum default of false, and a string enum default of the empty string
can become enum-member expressions under Patch 1 but remain literals under
Patch 2. Inputs must enable default-enum-member conversion and define a
property referring to an enum containing that default.

The member lookup changes differ too: Patch 1 compares strings with their
repr and non-strings directly. Patch 2 accepts either repr or the original
value. Patch 2 therefore additionally accepts a raw string matching a string
value, or a repr string matching a non-string value. Whether those storage
forms arise through ordinary schema parsing needs observation; the falsy
cases already expose the parser-level difference without constructing or
modifying internal models.

Planned independent public-interface cases:
- Parser.parse via JsonSchemaParser: referenced integer enum, default 0.
- generate: referenced string enum, default empty string.
- main: referenced boolean enum, default false and CLI conversion flag.

Tests will inspect generated output, not project source or private state.

## Observed results

Using the preinstalled Poetry environment, difftest confirmed all three tests
pass under Patch 1 and fail under Patch 2 (and the base commit).
The observed generated declarations under Patch 1 are:

- `choice: Optional[Choice] = Choice.integer_0`
- `choice: Optional[Choice] = Choice.field_`
- `choice: Optional[Choice] = Choice.boolean_False`

Patch 2 instead emits defaults `0`, `''`, and `False`, respectively.
Each final test asserts the corresponding observed Patch 1 declaration.
No private model construction, project replacement, or source inspection is
used by the tests. The lookup-storage difference is not separately tested:
these three public schema cases distinguish the patches at the earlier
truthiness gate and cover each requested entry point with a distinct input
class.
