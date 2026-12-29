# Behavioral analysis

Patch 1 filters actions using Python's `isinstance(action, str)`; Patch 2
uses the supplied validator's `is_type(action, "string")`. Both then run
the same IAM service/action checks. The difference is validator-defined
string semantics, not ordinary malformed non-string actions.

## Permissions.validate

The validator argument is public and the instance argument accepts Any.
A caller can supply a JSON Schema validator with an extended string type
checker accepting collections.UserString as well as str. With a UserString
containing an invalid IAM action, Patch 1 skips the action, while Patch 2
processes it and reports the invalid permission. This uses an external
JSON Schema validator's supported type-checker extension API, not replacement
of any cfnlint code. This candidate will be checked by difftest.

## RulesCollection.run and Rules.run

The supplied traces show these methods reach Permissions.validate through
JsonSchema, resource Properties, and IAM Policy validation. Their signatures
accept a template and configuration, not a validator. The built-in template
and standard validators, tested via their public is_type methods, reject
numbers, booleans, nulls, objects, lists, bytes, and UserString as strings,
and accept native strings. Changing Context.strict_types and
Context.is_resolved_value did not change these results. Thus ordinary IAM
Action inputs do not expose a difference. The caller-supplied validator
case above is not injectable through these runners' public interfaces.
No distinguishing runner test has yet been identified; smoke probes will
check an invalid ordinary action alongside a UserString action.

## Observed results

`difftest /work/test_diff.py` confirmed that the direct validator test passes
with Patch 2 (one diagnostic) and fails with Patch 1 (zero diagnostics).
The supplied validator uses composition: an external jsonschema validator
with its documented type-checker extension and a public cfnlint Context.
No cfnlint method or attribute is replaced.

A separate temporary observation probe exercised both runner methods under
all three versions with an AWS::IAM::ManagedPolicy PolicyDocument. For each
runner, both patches reported W3037 for the invalid native string and no
diagnostics for the UserString or integer action. The base version instead
reported W3037 for UserString and E3510 for the integer. These base-to-patch
changes do not distinguish the two patches, so they are not submitted as
tests. The final suite contains only the direct distinguishing test.
