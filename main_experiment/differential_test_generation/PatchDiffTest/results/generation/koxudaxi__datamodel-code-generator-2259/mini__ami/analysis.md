# Patch comparison and test plan

## Behavioral differences

1. The enum-default substitution pass differs in its guard. Patch 1 skips only
   `None`, whereas Patch 2 skips every falsy default. With enum-member defaults
   enabled, valid defaults of integer zero, boolean false, and the empty string
   therefore reach member lookup only in Patch 1. This can change generated field
   defaults from raw literals into enum member references. `None` is skipped by
   both patches; truthy defaults reach lookup in both.
2. Member lookup also differs. For strings Patch 1 compares only with the repr;
   for other values it compares only with the original value. Patch 2 compares
   with both representations, in field order. Thus Patch 2 can additionally
   match a raw string or a repr-encoded non-string. Ordinary string enums store
   repr-encoded strings, while numeric enums can store numeric values, so these
   ordinary truthy cases need not differ. Representation collisions or enum
   fields stored in the alternative representation could expose this second
   difference. It is not enough to call the lookup directly: all tests must
   reach it through the requested public entry points.

## Public call paths and revealing inputs

- `Parser.parse`: instantiate the public `JsonSchemaParser` subclass with a JSON
  schema string and `set_default_enum_member=True`. Its inherited parse method
  executes the enum-default substitution pass. Use an optional integer-enum
  property with default 0 to reveal the guard difference and numeric lookup.
- `generate`: supply a JSON Schema and enable `set_default_enum_member`; generate
  invokes the parser and writes the resulting models. Use a string enum with an
  empty-string default to reveal the guard difference on a quoted string value.
- `main`: use JSON Schema input/output files and the CLI option
  `--set-default-enum-member`. The CLI calls generate, which calls parse and the
  same substitution pass. Use a boolean enum with default false to reveal the
  guard difference on a boolean value.

The generated source is the public observable result. Tests will assert only
output behavior actually observed in differential runs. Each entry point gets
one small test with a distinct input class. No project internals, source
inspection, replacement project code, or runtime clock values are needed.

## Observations from differential execution

With Patch 1 the generated field lines are respectively:

- `choice: Optional[Choice] = Choice.integer_0`
- `choice: Optional[Choice] = Choice.field_`
- `choice: Optional[Choice] = Choice.boolean_False`

With Patch 2 they are respectively raw `0`, `''`, and `False` defaults.
The CLI returns `Exit.OK` with both patches. These observations confirm the
falsy-default guard difference across three distinct JSON Schema value classes.
The tests assert the observed Patch 1 outputs; they do not assume either patch
is correct. No separate representation-only difference is needed to distinguish
the patches through the requested interfaces.
