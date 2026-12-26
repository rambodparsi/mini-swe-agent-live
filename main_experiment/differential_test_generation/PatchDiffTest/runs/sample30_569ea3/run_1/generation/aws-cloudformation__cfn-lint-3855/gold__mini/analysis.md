# Behavioral analysis

Both patches preserve the array/type and two-operand guards, and both report JSON-identical operands with the original generic message. They differ after that identity check:

* Patch 1 keeps the old coercion/comparison logic. Non-identical operands whose coerced strings match produce `will always return True`. Patch 2 reports all literal pairs with the generic `will always return True or False` message. Input `[1, "1"]` exposes the difference directly through `EqualsIsUseful.equals_is_useful`.
* Patch 1 adds a literal-only unequal comparison branch, producing `will always return False`. Patch 2 instead produces the generic message. A condition with `Fn::Equals: ["left", "right"]` exposes this through `RulesCollection.run`.
* Patch 1 also retains string comparison for nonliteral operands. An intrinsic reference `{"Ref": "Name"}` and the literal string `"{'Ref': 'Name'}"` have identical Python string representations, despite not being equivalent CloudFormation operands. Patch 1 reports them as always true; Patch 2 does not report them because they are neither both literal nor JSON-identical. This exposes a difference in diagnostic presence through `Rules.run`.

For the two runners, the public rule registration interface will register the JSON schema rule and condition rules. The JSON schema traversal reaches condition Configuration, then Equals, then its EqualsIsUseful child rule. Filter diagnostics by the public W8003 rule ID to isolate this behavior from other validation. Use a declared string parameter for the intrinsic comparison and a minimal valid resource to avoid unrelated errors.

Each target receives one test for a distinct difference: normalized equality wording, unequal literal wording, and intrinsic-versus-string diagnostic presence. Expected values will be checked by executing the tests under both patches with difftest.

## Execution observations

The public directory loader (`create_from_directory`) loads and connects the built-in rules; registering only the four named rule classes did not emit these diagnostics. Tests use this loader on the installed package's rules directory, without reading project source.

The first difftest run confirmed the direct generic-message assertion passes Patch 2 and fails Patch 1. For unequal literals, Patch 1 emits a definite-false message and Patch 2 emits the generic message. For the intrinsic/string pair, Patch 1 emits a definite-true message while Patch 2 emits no W8003 diagnostic. Template condition processing presents the string operand first in the latter diagnostic; the final absence test does not depend on operand ordering.

Final assertions select Patch 2's observed behavior for all three targets. They check distinct effects: normalized literal equality wording, unequal literal wording, and suppression of a nonliteral false positive.
