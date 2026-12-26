# Patch comparison

## Semantic comparison

Both patches modify the same file and add exactly the same executable lines at
exactly the same location in `Permissions.validate`:

```python
if not validator.is_type(action, "string"):
    continue
```

The only visible differences are abbreviated Git object identifiers and the
non-executable context label on the hunk header (`def validate(` versus
`class Permissions(CfnLintKeyword):`). Neither changes the resulting Python code.
Neither patch changes any other function.

Both versions normalize the instance with `ensure_list`, then skip each action
that the validator does not classify as a string. Both retain identical handling
of string actions, including the universal wildcard, service/action strings,
invalid strings, and service/action wildcard patterns. Non-string scalar actions
and non-string members of action lists are skipped identically. Mixed lists
continue validating their string members identically. These inputs can reveal a
change relative to the unpatched base, but cannot distinguish Patch 1 from
Patch 2.

## Target relationships and revealing inputs

1. `src/cfnlint/rules/resources/iam/Permissions.py - Permissions::validate`:
   this is the directly modified generator. String, non-string, wildcard, and
   mixed-list inputs all execute identical code in the two patched versions.
   There is no distinguishing input.
2. `src/cfnlint/rules/_rules.py - RulesCollection::run`:
   the supplied call trace reaches Permissions.validate through rule matching,
   JSON Schema resource validation, IAM policy validation, and action validation.
   Both the caller and every intermediate function are unchanged. IAM policy
   templates containing any of the action classes above therefore produce the
   same diagnostics or exceptions under both patches. There is no distinguishing
   input.
3. `src/cfnlint/rules/_rules.py - Rules::run`:
   the supplied trace uses rule execution and match filtering before traversing
   the same schema/IAM validation chain. The caller, filtering, and validation
   chain are unchanged except for the identical guard. IAM templates with
   string, non-string, or mixed action values cannot distinguish these patches.

## Test decision

No semantic differential tests can be written for identical executable changes.
Do not manufacture an assertion about diff metadata or patch identity. Leave the
differential test module empty and record the equivalence for all three targets.
The existing permissions unit tests will be run with difftest as a corroborating
behavioral check; finite tests alone are not the basis of the equivalence claim.

## Execution result

Running the existing permissions unit test file with difftest collected its 13
parameterized cases, but all errored on the base and both patches because the
`validator` fixture is unavailable after relocation to the integration test
location. This is not behavioral confirmation and does not establish any
observed validation result. The equivalence conclusion follows from the
identical executable patch contents and unchanged callers.
