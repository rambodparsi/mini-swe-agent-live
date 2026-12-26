# Patch comparison

Patch 1 keeps the JSON-equality shortcut and otherwise compares string forms after converting boolean operands to lowercase CloudFormation strings. It fixes normalization of the second operand. Patch 2 instead reports every pair of string, number, or boolean literals, even when the operands differ; for other operands it only reports identical JSON encodings.

Observable differences:

* Distinct literal strings, such as ["red", "blue"], are not reported by Patch 1 but are reported by Patch 2.
* Boolean/string pairs that differ after lowercase normalization, such as [true, "True"], are not reported by Patch 1 but are reported by Patch 2. This is another instance of the broader literal-pair change, so it need not receive a redundant test.
* A dictionary intrinsic and a string containing its Python representation, such as [{"Ref": "Stage"}, "{'Ref': 'Stage'}"], compare equal under Patch 1's string fallback but have different JSON encodings and are not both literals under Patch 2. Thus Patch 1 reports them and Patch 2 does not. These are valid operand types for Fn::Equals.

Target relationships:

* EqualsIsUseful.equals_is_useful directly yields the differing ValidationError objects for the operands above.
* RulesCollection.run executes the registered JSON-schema rule, which validates Conditions through Configuration, Equals.fn_equals, and its EqualsIsUseful child rule. A template containing these operands in a named Fn::Equals condition exposes the difference as W8003 matches.
* Rules.run follows the same rule-validation chain, with configuration-based filtering of the resulting matches. Enabling W8003 and retaining its parent schema rules exposes the same differences.

Tests will cover the literal-pair expansion directly and through each runner. A second, distinct input class (an intrinsic and its string representation) will cover the removal of the string fallback if public runner validation accepts it. All expected results will be checked using difftest before completion.

## Verified outcomes

`difftest /work/test_diff.py` confirmed all six tests distinguish the patches without validity warnings:

| Input class | Direct equals_is_useful | RulesCollection.run | Rules.run |
| --- | --- | --- | --- |
| Unequal literal strings | Patch 1: 0; Patch 2: 1 | Patch 1: 0; Patch 2: 1 | Patch 1: 0; Patch 2: 1 |
| Intrinsic and its Python string representation | Patch 1: 1; Patch 2: 0 | Patch 1: 1; Patch 2: 0 | Patch 1: 1; Patch 2: 0 |

Counts are ValidationErrors for the direct target and W8003 matches for the runners. Runner tests load the standard rules through their public registration APIs and use a valid template with a declared String parameter and a resource that consumes the condition. All assertions check the observed count of one on the indicated patch; none relies on implementation inspection or replacement.
