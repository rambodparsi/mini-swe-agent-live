# Semantic differences and test plan

Patch 1 changes normalization of a boolean second operand: it converts `second`
to the lowercase string `true` or `false`. Patch 2 instead retains the original
bug, assigning a string based on the truthiness of `first` back to `first`.
Patch 2 additionally warns about unequal scalar literals and changes the equal
operand diagnostic from “will always return True or False” to “will always
return True”. Neither patch is assumed correct.

The direct equals_is_useful entry point exposes all of these changes. For
`["", False]`, Patch 1 compares an empty string to `false` and emits nothing;
Patch 2 compares `false` to `False` and emits its new always-false warning.
This is the direct-method test's input, exercising the second-boolean case.

RulesCollection.run reaches the rule through JsonSchema, Conditions
configuration, and Fn::Equals validation. A template with the condition
`Fn::Equals: ["alpha", "beta"]` isolates the new unequal-literal warning:
Patch 1 emits no EqualsIsUseful match while Patch 2 emits one.

Rules.run reaches the same validator chain, adding its normal match filtering.
A template with `Fn::Equals: [1, "1"]` emits one warning in either
patch, but with different text. The test checks this message to isolate the
wording difference without boolean conversion or unequal-literal behavior.

Tests will load rules through the public directory loader and use the warning
rule's public ID to select its matches. All templates contain a valid resource
so unrelated missing-resource diagnostics do not affect the comparisons.
Expected values will be confirmed with difftest before submission.

## Verification results

The final difftest run confirmed all three distinctions:

- `test_equals_is_useful_second_boolean`: Patch 1 returns no errors; Patch 2
  returns one error with message `['', False] will always return False`.
- `test_rules_collection_run_unequal_literals`: Patch 1 returns zero W8003
  matches; Patch 2 returns one.
- `test_rules_run_equal_literal_message`: both return one W8003 match.
  Patch 1 reports `['1', 1] will always return True or False`; Patch 2 reports
  `['1', 1] will always return True`. The runner's diagnostic presents these
  operands in the reverse order from the template input.

An initial probe with identical string literals produced the unchanged
“True or False” diagnostic in both patches. Thus the changed wording is
exposed with mixed scalar types that compare equal after conversion, not
with the identical-string input. Both runners in the final tests use their
public directory-loading interfaces; no project behavior is replaced.
