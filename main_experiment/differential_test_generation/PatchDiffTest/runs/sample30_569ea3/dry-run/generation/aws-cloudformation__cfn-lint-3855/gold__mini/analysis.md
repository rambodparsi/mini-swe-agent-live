# Behavioral analysis

The modified method is EqualsIsUseful.equals_is_useful (W8003). Both patches
retain the array/type and two-element guards. Identical JSON serializations
still produce the same generic 'True or False' diagnostic in both patches.

Patch 1 retains the fallback conversion/comparison logic, including its existing
asymmetric handling of a boolean second operand. When the converted strings
are equal it now reports specifically 'True'; when two Python scalar operands
have unequal converted strings it reports specifically 'False'. Patch 2 instead
reports the generic 'True or False' diagnostic for every pair recognized as
string/number/boolean by the validator, and removes the conversion fallback.
Thus distinct literal operands produce different diagnostic text, even when
both patches agree on warning presence. Mixed representations such as [1, '1']
produce 'True' only in Patch 1. Unequal strings ['left', 'right'] produce 'False'
only in Patch 1. Identical literal operands are not useful distinguishing inputs
because the earlier identical-JSON branch is unchanged.

There is also a warning-presence difference: an intrinsic expression and a
string matching its Python representation, e.g. [{'Ref': 'Env'}, "{'Ref': 'Env'}"],
have unequal JSON encodings but equal str() representations. Patch 1 flags
these as always True, whereas Patch 2 does not flag them because the operands
are not both literals. Identical intrinsic expressions remain flagged in both.

RulesCollection.run and Rules.run reach this method through the registered
JSON-schema rule, Conditions configuration validation, and the Fn::Equals
child rule. Their observable Match objects therefore expose both the changed
message and the changed warning presence. Tests will load the normal rule set,
use an otherwise valid in-memory template, and select W8003 matches by public
rule ID to avoid coupling to unrelated rules.

Planned nonduplicative tests:
* equals_is_useful: mixed number/string [1, '1'], asserting Patch 1's exact
  constant-True message.
* RulesCollection.run: unequal literal strings, asserting Patch 1's exact
  constant-False message after template validation.
* Rules.run: Ref versus its string representation, asserting Patch 2's absence
  of W8003 after the configured runner's filtering.

All assertions will be verified by difftest; neither implementation is presumed
correct. Inputs use normal Fn::Equals operands and the public validator/runner
interfaces, with no replacement of project code or private-state access.

## Observed validation

`difftest /work/test_diff.py` confirmed all three differences without validity
warnings. The direct mixed-literal test and collection unequal-literal test
pass under Patch 1 and fail under Patch 2. The configured Rules.run test passes
under Patch 2 and fails under Patch 1. The base version fails all three tests.
No revision of the tests was needed.
