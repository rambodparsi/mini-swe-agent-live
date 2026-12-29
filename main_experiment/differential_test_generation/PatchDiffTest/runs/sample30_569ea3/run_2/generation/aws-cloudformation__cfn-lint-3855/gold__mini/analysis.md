# Observable patch differences and test plan

## Direct rule
Both patches reject non-arrays and arrays of the wrong length, and both report JSON-identical operands using the original generic diagnostic. Those cases do not distinguish the patches.

Patch 1 retains comparison of Python string representations after boolean normalization. Consequently an intrinsic object and a literal containing its Python representation, such as `[{"Ref": "Environment"}, "{'Ref': 'Environment'}"]`, produce a warning in Patch 1 but not Patch 2. Patch 2 only reports primitive pairs or JSON-identical operands. The direct `equals_is_useful` test will check this warning-presence difference.

## Integration through the runners
Both runners reach the changed method through JsonSchema, Conditions Configuration, and Equals, as shown in the supplied traces. The warning rule must be enabled and registered alongside those parent rules. Tests will use a template with a valid resource and a condition, then select W8003 matches from the public runner output.

For non-identical primitive values whose normalized strings are equal, such as `[1, "1"]`, Patch 1 reports `will always return True`, whereas Patch 2 reports `will always return True or False`. The RulesCollection.run test will check that distinct diagnostic behavior.

For unequal primitive strings, such as `["blue", "green"]`, Patch 1 reports `will always return False`, whereas Patch 2 reports `will always return True or False`. The Rules.run test will check that distinct diagnostic behavior.

The two primitive tests exercise separate branches (equal after coercion versus unequal). They do not rely on the unchanged JSON-identical fast path. Patch 1 also retains an asymmetric boolean normalization bug, but no extra test is needed for the selected differences.

All tests use public constructors and runner methods, real rule registration, and observable ValidationError or Match messages. No project implementation is replaced or inspected.

## Observed outcomes
The diagnostic probes run with `difftest` confirmed:
- Intrinsic/string collision: Patch 1 emits one constant-true diagnostic; Patch 2 emits none. The final test asserts the observed Patch 2 empty result.
- Coercion-equal literals through RulesCollection.run: Patch 1 emits one constant-true diagnostic; Patch 2 emits one generic diagnostic. The final test asserts Patch 1's message suffix.
- Unequal strings through Rules.run: Patch 1 emits one constant-false diagnostic; Patch 2 emits one generic diagnostic. The final test asserts Patch 1's message suffix.

Integration messages can render the operand pair in a different order after condition processing. Tests intentionally assert only the stable result-specific suffix and number of W8003 matches, not that rendering order. Each test constructs independent rules and templates.
