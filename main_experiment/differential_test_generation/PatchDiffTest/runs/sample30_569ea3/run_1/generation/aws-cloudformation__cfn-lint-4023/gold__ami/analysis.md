# Patch comparison

## Guards and reachable behavior

Patch 1 skips an action unless `isinstance(action, str)` is true. Patch 2
skips it unless `validator.is_type(action, "string")` is true. The project's
standard and CloudFormation validators implement the latter by delegating to
the built-in string type checker, whose predicate is precisely
`isinstance(instance, str)`. There is no coercion or context-dependent string
classification in that method. Both include string subclasses.

The SAM-transform early return and action normalization happen before the
changed guard and are identical. After the guard the remaining code is
identical. Thus strings (valid actions, invalid actions, wildcards, empty
strings) follow identical validation paths, while numbers, booleans, null,
objects and nested arrays are skipped by both patches. Mixed lists preserve
the same subsequent errors and early returns.

## Target relationships

* `Permissions.validate`: directly executes the guard. Neither standard
  validator provides an input class for which the predicates differ.
* `RulesCollection.run`: initializes and links rules, invokes JsonSchema's
  match method, and collects its matches. Resource/property and IAM-policy
  validation eventually invoke Permissions.validate. The validators on this
  path retain the built-in string checker, so both the validation results and
  exception handling agree.
* `Rules.run`: invokes the same rule validation chain, then applies its own
  match filtering. No upstream difference exists for that filtering to expose.

## Potential but excluded distinction

A custom validator with a different `is_type` implementation could make the
expressions differ. The repository's validator factory and public `extend` /
`evolve` APIs do not expose replacement of the string type checker. Installing
a replacement checker or overriding the project's method would violate the
no-replaced-project-code rule. Side-effectful custom objects or validators are
not a supported template-input class establishing a difference here.

## Verification plan

Use a temporary diagnostic test file with scalar and mixed-list action inputs
through Permissions.validate and a minimal IAM Role policy through both public
rule runners. Run it using difftest. These are equivalence probes, not claimed
differentiating tests; remove them from the submitted test file if both patches
agree. Report no difference rather than submit tests that pass both patches.

## Observed verification results

Ran the 11 temporary probes twice using difftest. All 11 passed under Patch 1
and Patch 2; zero had different outcomes. The second run had no validity
warnings. The base version raised TypeError on integer, boolean, null and
mixed-list action probes, while both patches completed them. Both runner
probes completed under all three versions (runner completion alone is not an
assertion that no validation errors were reported). These observations agree
with the predicate equivalence above. Removed the equivalence probes because
they do not satisfy the requirement for differentiating tests.
