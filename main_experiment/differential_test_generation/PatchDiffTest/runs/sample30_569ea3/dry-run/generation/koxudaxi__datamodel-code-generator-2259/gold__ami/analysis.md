# Patch behavior analysis

## Target and public call path

The target is `datamodel_code_generator.__main__.main`. With JSON Schema input
and `--set-default-enum-member`, generation reaches the parser's enum-default
selection step, which calls `Enum.find_member`. Thus generated Python defaults
(or CLI generation failures) expose differences without calling internal APIs.

## Differences and revealing inputs

1. Patch 1 compares a stored field default against both `repr(value)` and the
   original value. Patch 2 first calls `.strip()` on every encountered field
   default. If numeric enum defaults are stored as numbers, Patch 1 can match
   them directly, whereas Patch 2 raises an attribute error. An object property
   referring to an integer enum, with an integer default, reveals this through
   CLI success versus failure. The runtime probe will establish the actual
   representation used by generation.

2. Patch 2 removes any run of single or double quote characters at both ends
   of the string form of the requested value and the stored default, before
   trying the original repr comparison. This can conflate distinct string enum
   values and select an earlier member instead of the exact match selected by
   Patch 1. A referenced string enum with values `"'red'"` and `"red"`, in that
   order, and default `"red"`, reveals this in the generated member reference.

3. Patch 2's string conversion does not decode Python representation escapes.
   Its quote stripping can nevertheless conflate string values whose actual
   leading/trailing quote characters differ. This belongs to the same class as
   item 2 and does not need a duplicate test.

All probes and final assertions will use temporary JSON Schema input files,
CLI arguments, and generated output files. No project implementation will be
read or replaced. Assertions will be chosen after observing difftest output.

## Observed results and final test selection

- Integer enum `[1, 2]`, default `2`: Patch 1 returns CLI status 0 and generates
  `value: Optional[Choice] = Choice.integer_2`. Patch 2 returns status 1 and
  creates no output file. The base returns status 0 but leaves default `2`.
- The initial single-quoted string example does not distinguish the patches:
  generation escapes the embedded single quotes, and both select `Choice.red`.
- Using enum values `['"red"', 'red']` instead does distinguish them. Both return
  status 0. Patch 1 generates `value: Optional[Choice] = Choice.red`, whereas
  Patch 2 generates `value: Optional[Choice] = Choice.field_red_`, referring to
  the earlier member whose actual value includes double quotes.

The final two tests assert these observed Patch 1 behaviors. The first covers
numeric handling and the second covers string identity/order-sensitive quote
stripping. They exercise distinct differences through the public CLI.
