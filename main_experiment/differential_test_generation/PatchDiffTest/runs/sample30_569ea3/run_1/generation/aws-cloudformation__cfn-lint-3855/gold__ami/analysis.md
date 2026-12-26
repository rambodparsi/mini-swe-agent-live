# Behavioral differences and test plan

Patch 1 fixes conversion of a boolean second operand: it assigns the normalized
lowercase string to `second`, not `first`. It still emits the original generic
"will always return True or False" message only when the converted operands
compare equal.

Patch 2 retains the second-operand bug, changes the equal-operands message to
"will always return True", and adds a "will always return False" warning for
unequal operands whose original values are both scalar literals.

The direct entry point uses the validator's type checks and string conversion.
For `["true", True]`, Patch 1 normalizes both operands to `"true"` and emits the
generic warning. Patch 2 leaves the second operand as Python `True`; the strings
are unequal and its scalar check emits the false warning instead. A direct
`equals_is_useful` test will check this classification difference.

Both rule runners invoke the JSON-schema rule, which validates Conditions using
the condition configuration rule and Fn::Equals rule, whose child rule is W8003
(EqualsIsUseful). W8003 must be enabled explicitly because it is a warning.

For `RulesCollection.run`, a template with `Fn::Equals: ["left", "right"]`
reveals Patch 2's additional unequal-scalar warning: Patch 1 produces no W8003
match, while Patch 2 produces one reporting a constant false condition.

For `Rules.run`, a template comparing integer `1` to string `"1"` reveals
Patch 2's changed message after string conversion: Patch 1 says "True or False",
while Patch 2 says only "True". The runner's diagnostic displays the operands as
`['1', 1]`, as observed in difftest. Identical Ref expressions were also probed,
but their diagnostics are unchanged under both patches, so they are not used in
the final tests. Equality before coercion does not reveal the changed branch.
The Rules instance is constructed from the public rule mapping returned by
`get_rules`, and run with a ConfigMixIn enabling W8003.

Tests will use only public constructors, rule registration/loading, validation,
and returned diagnostics, with no project replacements or source inspection.

## Observations from difftest

- Direct boolean-second input: Patch 1 emits `['true', True] will always return True or False`; Patch 2 emits `['true', True] will always return False`.
- Collection unequal literals: Patch 1 emits no W8003; Patch 2 emits `['left', 'right'] will always return False`.
- Rules coercion-equal literals: Patch 1 emits `['1', 1] will always return True or False`; Patch 2 emits `['1', 1] will always return True`.

Each final assertion uses the observed Patch 2 result. These are three distinct
behaviors: retained second-boolean misclassification, added unequal-literal
diagnostics, and changed wording for coercion-equal values.
