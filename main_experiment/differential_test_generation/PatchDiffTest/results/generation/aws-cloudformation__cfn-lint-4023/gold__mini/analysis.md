# Patch comparison

## Semantic comparison

Both patches modify the same file and add exactly the same executable statements
at the start of the same `for action in actions` loop:

```python
if not validator.is_type(action, "string"):
    continue
```

The differing abbreviated index hashes and the trailing context in the hunk
header (`def validate(` versus `class Permissions(CfnLintKeyword):`) are diff
metadata, not changes to Python code. Neither patch changes any other statement.
Thus there is no semantic difference between these patches.

## Targets and revealing inputs

1. `src/cfnlint/rules/resources/iam/Permissions.py - Permissions::validate`
   Both patches skip each action that the validator does not classify as a
   string. Both retain the same validation for strings, including `*`, valid
   actions, invalid actions, and malformed service/action strings. Scalar
   inputs and lists, including mixed string/non-string lists, cannot distinguish
   the two patches: the normalization and subsequent validation are identical.
   Non-string actions may reveal a difference from the base revision, but not
   between Patch 1 and Patch 2.

2. `src/cfnlint/rules/_rules.py - RulesCollection::run`
   The supplied call trace reaches Permissions.validate through rule matching,
   JSON Schema validation, resource properties, and IAM policy validation.
   Neither patch changes this caller or any intermediate function. IAM Action
   and NotAction inputs that reach the changed loop therefore receive the same
   treatment with both patches, including the same propagated diagnostics and
   exceptions. There is no distinguishing input.

3. `src/cfnlint/rules/_rules.py - Rules::run`
   The supplied call trace reaches the same Permissions.validate implementation
   through rule execution and match filtering. These surrounding operations are
   unchanged. Any IAM policy input reaching the type check produces identical
   behavior in both patches; filtering cannot distinguish identical results.
   There is no distinguishing input.

## Test decision

No differential tests can satisfy the requirement to pass with one patch and
fail with the other. Do not introduce artificial assertions, source inspection,
patch identification, or tests that merely distinguish either patch from the
base. The differential test file therefore intentionally contains no tests.
The existing permissions tests will be run with difftest as a behavioral sanity
check; that finite check supplements, rather than establishes, the equivalence
of the identical changes.

## Validation outcome

Running the existing permissions test file with difftest resulted in setup
errors for all 13 cases on all three revisions: the directory-scoped `validator`
fixture was not available after the file was copied into test/integration.
Consequently this run provides no runtime evidence of validation behavior.
The no-difference conclusion rests on the identical executable patch changes,
not on these setup errors.
