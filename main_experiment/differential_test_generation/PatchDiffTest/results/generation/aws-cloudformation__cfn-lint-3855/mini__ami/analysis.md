# Behavioral analysis

Patch 1 retains the existing two-stage comparison: JSON-identical operands are
reported, then booleans are normalized to lowercase strings and Python string
representations are compared. Its change correctly normalizes the second operand
rather than overwriting the first.

Patch 2 instead reports every pair of string, number, or boolean literals,
regardless of equality. For operands outside those scalar types, it reports only
JSON-identical operands; it removes the string-representation fallback.

Observable differences:

* Unequal literal strings (for example, ["dev", "prod"]) produce no diagnostic
  under Patch 1 and one under Patch 2.
* A boolean paired with a differently capitalized string (for example,
  [true, "True"]) is not equal after Patch 1's normalization, but Patch 2 reports
  it because both operands are literals.
* A valid intrinsic expression paired with a literal matching its Python string
  representation (for example, [{"Ref": "Environment"}, "{'Ref': 'Environment'}"])
  is reported by Patch 1's fallback but not Patch 2. This compares a valid Ref
  operand to a valid string operand; the parameter will be declared in the
  integration template.

The direct equals_is_useful method exposes these differences as validation errors.
RulesCollection.run and Rules.run reach that method through the JSON-schema rule,
the Conditions configuration rule and the Fn::Equals rule (as shown in the supplied
call traces). With W8003 enabled, they expose the difference as lint matches. The
Rules runner also applies configuration-based match filtering, so warning inclusion
must be explicit. Integration tests will isolate W8003 rather than assert unrelated
schema diagnostics.

Planned coverage: unequal literal strings through equals_is_useful, boolean/string
capitalization through RulesCollection.run, and intrinsic/string representation
collision through Rules.run. All use public constructors and runner methods.

## Verified results

The final difftest run reports all three tests passing under Patch 1 and failing
under Patch 2, with no validity warnings. Observed counts are respectively:

| Test input / interface | Patch 1 | Patch 2 |
| --- | --- | --- |
| Unequal strings / equals_is_useful | 0 errors | 1 error |
| Boolean and capitalized string / RulesCollection.run | 0 W8003 | 1 W8003 |
| Ref and representation string / Rules.run | 1 W8003 | 0 W8003 |

The runners use the normal built-in rule loading APIs and filter returned matches
by their public rule identifiers. No project implementation is replaced or
inspected by the tests.
