# Patch behavior and public entry points

All three targets eventually call Parser.__set_default_enum_member. Tests must enable
`set_default_enum_member` (or the matching CLI flag) so enum-default resolution runs.
JsonSchemaParser.parse is the concrete public implementation of Parser.parse;
generate selects that parser for JsonSchema input, and main invokes generate.

Patch 1 retains the truthiness guard, skipping scalar zero, False and empty strings.
Its matcher calls .strip on enum field defaults, then compares stringified values
with surrounding quotes removed. Patch 2 only skips None and compares strings by
repr, while comparing nonstrings as their native values.

Distinct input classes to investigate:

1. A nonzero integer enum default: Patch 1 may raise AttributeError if enum field
   defaults are stored as native integers; Patch 2 can resolve native integer
   members. Exercise through JsonSchemaParser.parse.
2. A zero integer enum default: Patch 1 skips resolution entirely; Patch 2 visits
   the default and can render an enum-member reference rather than a bare zero.
   Exercise through generate, checking emitted source.
3. Two distinct string enum values differing only by surrounding quote characters:
   Patch 1's stripping can select the first (wrong) member, whereas Patch 2's
   exact repr comparison selects the actual value. Put the quoted value first,
   and use the unquoted value as a truthy default. Exercise through main and
   inspect emitted source (or execute that generated source to observe the
   selected member's value).

These inputs are ordinary JSON Schema objects with enum-valued properties. No
project code is mocked, and test observations use only public return values,
exceptions, and generated output. The investigation will verify these candidate
behaviors with difftest before fixing assertions.

## Confirmed observations

Difftest confirms native numeric enum field storage. For a default of 1, Patch 1
raises `AttributeError: 'int' object has no attribute 'strip'`; Patch 2 emits
`choice: Optional[Choice] = Choice.One`. The base emits a bare 1.

For a default of 0, Patch 1 and the base emit `choice: Optional[Choice] = 0`;
Patch 2 emits `choice: Optional[Choice] = Choice.Zero`.

For enum values `['"ready"', 'ready']` with names `Quoted`, `Plain` and default
`ready`, both CLIs return Exit.OK. Patch 1 emits a default of `Choice.Quoted`,
while Patch 2 (and the base) emits `Choice.Plain`.

The final tests assert these observed Patch 2 behaviors. Each targets a separate
input class and public entry point, and no test repeats another test's difference.
