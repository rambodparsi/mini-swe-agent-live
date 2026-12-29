# Semantic differences and test plan

The supplied diffs show that these patches are not equivalent.

* Patch 1 corrects the second-Boolean assignment: the second operand is
  converted to lowercase `true`/`false`, rather than overwriting the first.
  For `["false", False]`, Patch 1 recognizes equal normalized values and
  reports `will always return True or False`. Patch 2 retains the overwrite
  bug and reports `will always return False` instead. A direct call to
  `EqualsIsUseful.equals_is_useful` exposes this distinction.
* Patch 2 adds a diagnostic for unequal primitive operands. For
  `["left", "right"]`, Patch 1 emits nothing and Patch 2 reports
  `will always return False`. A condition containing that Fn::Equals
  should expose this through `RulesCollection.run`.
* For equal operands such as `["same", "same"]`, both emit a diagnostic,
  but Patch 1 says `will always return True or False` and Patch 2 says
  `will always return True`. A condition containing that Fn::Equals
  should expose this through `Rules.run`.

The provided call traces establish the relationship: each rule runner invokes
JsonSchema, which validates Conditions via Configuration, dispatches Fn::Equals
to Equals.fn_equals, and invokes the EqualsIsUseful child rule. The integration
tests must load the full rule hierarchy and enable the child warning. They will
filter public matches by the child rule's ID to avoid unrelated diagnostics.

The tests will use public constructors, registration/loading APIs, validator
calls, and match/error fields only. Observations with difftest will determine
final assertions; neither patch is treated as an oracle for correctness.

## Observations and final coverage

Initial assertion-free probes were run with difftest before adding assertions.
For the direct Boolean input, the observed verdict was `True or False` with
Patch 1 and `False` with Patch 2. For unequal string literals, all three public
interfaces emitted no W8003 under Patch 1 and one `False` diagnostic under
Patch 2.

Integration validation can reorder the Boolean operands: the diagnostic can
show `[False, 'false']` instead of `['false', False]`. In the final combined
probe, both runners reported `True or False` under Patch 1 and `True` under
Patch 2. The tests therefore compare the public diagnostic verdict suffix,
not the incidental printed operand ordering. This also exercises the changed
constant-result message when the Boolean is first after template processing.
An earlier equal-string probe did not consistently expose the advertised
message change, so there is no separate test relying on that input.

The final two tests each cover all three requested targets, avoiding duplicate
tests for the same semantic difference at separate layers:

1. `test_equals_is_useful_and_run_second_boolean` checks one diagnostic per
   interface with the Patch 1 verdict `True or False`.
2. `test_equals_is_useful_and_run_unequal_literals` checks one diagnostic per
   interface with the Patch 2 verdict `False`.

Final difftest result: the Boolean test passes Patch 1 and fails Patch 2;
the unequal-literal test fails Patch 1 and passes Patch 2. Both fail on the
base version. No validity warnings were reported.
