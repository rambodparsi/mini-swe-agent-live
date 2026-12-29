# Patch comparison

Patch 1 skips an action unless `isinstance(action, str)` is true. Patch 2
instead skips it unless `validator.is_type(action, "string")` is true.
The remaining permission parsing and diagnostic generation are unchanged.

The project's public StandardValidator and CfnTemplateValidator classify Python
strings as strings, and reject integers, floats, booleans, null, arrays,
objects and bytes as strings. String subclasses are also strings. Thus the
changed predicates have the same meaning for the project's validators.

A difference would require a validator with a different definition of string.
There is no supported public type-checker configuration on these validators;
replacing their methods or private type checker would violate the test rules.
A fabricated validator is not evidence of a difference in the project's
supported validation paths.

## Targets and revealing input classes

* Permissions.validate directly applies the guard to each action after list
  normalization. Scalar strings (valid, invalid and wildcard), string subclasses,
  non-string scalars, and mixed lists exercise both guard outcomes. None is
  expected to distinguish the patches with the project's validators.
* RulesCollection.run reaches Permissions.validate through JSON schema resource
  validation, IAM policy validation, and the Action keyword. Invalid action
  types can additionally produce schema errors, but the permission guard has
  the same outcome in both patches. An IAM Policy containing mixed action types
  exercises this path without replacing project code.
* Rules.run reaches the same validator through rule execution and match
  filtering. A policy with a malformed action exercises permission diagnostics;
  numeric and intrinsic-function action entries exercise skipped entries.
  Filtering cannot create a difference when the underlying errors agree.

The test file will contain public-interface comparison probes, not purported
differentiating tests. If difftest confirms equal results, the target report
will explicitly state that no distinguishing tests were found.

## Observed difftest results

Both patches produced identical results for all three probes. Direct validation
returned no errors for accepted actions and skipped non-string entries, and one
format error for `invalid`. Both runner APIs produced exactly the same W3037
format warning when numeric and intrinsic-function entries preceded `invalid`.
The base version instead raised TypeError directly or emitted E3510 through the
runners. This confirms the probes reach the changed guard, while demonstrating
only the shared change from base, not a difference between the patches.

The retained tests assert these observed shared results. They are regression
probes, not differentiating tests, and are therefore not listed as distinguishing
coverage in the target report. No supported semantic difference was found.
