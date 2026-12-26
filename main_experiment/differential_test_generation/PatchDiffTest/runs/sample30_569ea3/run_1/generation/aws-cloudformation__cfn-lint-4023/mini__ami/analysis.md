# Patch comparison

Patch 1 skips an action unless `isinstance(action, str)` is true. Patch 2
skips it unless `validator.is_type(action, "string")` is true. All subsequent
permission validation is unchanged.

The only possible distinction is an action whose Python string classification
differs from the validator's JSON Schema string classification. Public API
probes of the project's CfnTemplateValidator and StandardValidator have not
found such an action: ordinary strings, string subclasses, and decoded string
nodes are strings; numbers, booleans, null, bytes, dates, mappings, intrinsic
function mappings, and lists are not strings. Context(strict_types=False) does
not change these results. Dynamic-reference strings remain strings too.

## Targets and candidate inputs

* Permissions.validate: scalar/list invalid permission strings should produce
  identical permission errors; scalar/list nonstrings should be skipped by
  both patches. Mixed lists exercise the per-action guard. These classes do
  not currently reveal a patch difference.
* RulesCollection.run: resource property validation reaches Policy.validate,
  which invokes Permissions.validate through the IAM policy schema. An IAM
  role with inline policy Action or NotAction containing invalid strings and
  nonstrings exercises the guard via the real rule collection. The standard
  validator has the same string classification, so no difference is expected.
* Rules.run: the same resource/schema/permission path is reached, with match
  filtering performed by Rules. The same inline-policy inputs should give the
  same matches; filtering cannot create a difference in identical underlying
  permission errors.

A hypothetical replacement validator with an incompatible definition of
"string" could distinguish the guards. No built-in public validator
configuration investigated exposes that distinction. Tests will not replace
project code or its type predicates to manufacture one.

Before submitting a no-difference report, run temporary public-interface
checks under difftest for each target. Retain distinguishing tests only if
such a check actually produces different behavior.

## Observed difftest results

Temporary probes were run under the base commit and both patches, then their
observed patch results were encoded as assertions and rerun. All three probes
passed under both patches and failed under the base commit.

For Permissions.validate, the counts for null, boolean, integer, float, empty
mapping, Ref mapping, empty list, empty string, wildcard, valid permission,
invalid permission, and mixed list were respectively:
`0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 1` under both patches.

For both rule runners, a role inline policy containing invalid permission
strings and nonstrings in Action and NotAction produced two ordinary E3510
matches and two W3037 matches under each patch. Neither patch produced an
exception diagnostic. The base additionally produced two E3510 exception
matches. Match ordering was not used, because it varied between runs.

Conclusion: no distinguishing input was found for the project's built-in
validator path. The patches differ syntactically in delegating the type check,
but the exercised public validators classify actions identically. No
non-distinguishing probe tests are included in the submitted test file.
