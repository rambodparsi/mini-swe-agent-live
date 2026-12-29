# Behavioral analysis

Patch 1 fixes normalization of the second boolean operand, retaining the original comparison algorithm: equal JSON representations warn; otherwise booleans become lowercase strings and the string representations are compared. Patch 2 instead warns for any pair of scalar literals (strings, numbers, booleans), or equal JSON representations, and removes the fallback comparison.

## Differences and revealing inputs

1. Unequal literal operands: `["blue", "green"]` yields no warning with Patch 1 but one W8003 warning with Patch 2. Boolean spelling is another instance: `[true, "True"]` is not equal after Patch 1's lowercase normalization, but Patch 2 warns because both operands are literals. These are one behavioral class, so use only the unequal strings in the tests.
2. A literal string equal to Python's representation of an intrinsic expression: `[{"Ref": "Stage"}, "{'Ref': 'Stage'}"]`. Patch 1's string-conversion fallback warns; Patch 2 does not, because one operand is not a scalar literal and the JSON representations differ. A String parameter named Stage makes this a valid dynamic condition in the integration tests. This uses a normal string operand, not an invalid operand type.

Equal scalar literals, normalized-equal booleans or numbers and strings, and identical intrinsic expressions warn under both patches. Arrays of invalid length and non-array instances return without warnings under both patches. There is no distinguishing test needed for these shared behaviors.

## Target relationships and planned coverage

- `EqualsIsUseful.equals_is_useful`: invoke directly using `CfnTemplateValidator({})`, as in the existing tests. Count the yielded validation errors for each of the two distinguishing classes.
- `RulesCollection.run`: load the project's built-in rules with W8003 enabled, pass a Template with one named Fn::Equals condition, and observe W8003 matches. JsonSchema validation reaches condition Configuration, then Equals.fn_equals, then the changed EqualsIsUseful rule.
- `Rules.run`: load the same built-in rules, enable W8003 with ConfigMixIn, and pass the same kind of Template. This runner also reaches JsonSchema -> Configuration -> Equals -> EqualsIsUseful; its public result is a filtered stream of Match objects rather than the validation errors seen directly.

For each runner, use one test per difference. The tests assert the Patch 2 warning for unequal literal operands and the Patch 1 warning for the expression/string pair. Exact observed results will be checked with difftest, and test setup revised if required.

## Observed difftest results

All six tests distinguish the patches, with no validity warnings. For each of the three targets:

- Unequal literals: Patch 1 produces zero relevant diagnostics; Patch 2 produces one. The test asserting one passes only on Patch 2.
- Expression/string pair: Patch 1 produces one relevant diagnostic; Patch 2 produces zero. The test asserting one passes only on Patch 1.

The unpatched base has the same outcomes as Patch 1 on these inputs. Both runner setups successfully reach the modified rule using built-in rule registration and public interfaces.
