# Patch comparison

## Changed decision

Patch 1 skips each action unless `isinstance(action, str)` is true.
Patch 2 skips it unless `validator.is_type(action, "string")` is true.
Everything after that decision is unchanged. A distinguishing input therefore
requires these two predicates to disagree for the validator actually used.

## Public API investigation (before writing tests)

The public CfnTemplateValidator reports the same string classification as
Python for strings, empty strings, numbers, booleans, nulls, lists, dictionaries,
and CloudFormation Ref/Sub/Join/If intrinsic expressions. Setting the public
Context.strict_types flag to either value does not change these observations.
YAML decoding produces str subclasses for scalar strings, which are also
recognized as strings. No supported differing classification was identified.

A custom validator with a redefined string type could make the expressions
formally different, but modifying or substituting the project's validation
behavior is not a valid distinguishing test under the supplied constraints.
No such modification is used here.

## Target relationships and planned checks

1. Permissions.validate is the changed generator. Plain strings exercise the
   unchanged action lookup; non-string scalars and collection elements exercise
   the new guard. An empty dictionary previously produces an invalid-action
   diagnostic; both patches should skip it. Mixed action lists check that the
   same valid and invalid strings survive filtering.
2. RulesCollection.run calls the JSON schema resource checks, then IAM policy
   validation, which invokes Permissions.validate for Action/NotAction. A
   ManagedPolicy with mixed string/dictionary actions reaches this chain. The
   outer policy schema can still report a type error even when Permissions
   skips a non-string action. There is no independently changed runner logic.
3. Rules.run reaches the same keyword through its rule iteration and filtering.
   The same ManagedPolicy exercises that path. Its public configuration and
   rule-loading APIs do not provide a differing string type definition.

## Verification plan

Run temporary diagnostic tests with difftest using observed baseline outputs
for dictionary-containing actions. Both patches should remove the same
Permissions warning while leaving the same outer schema type diagnostic.
These diagnostic tests are not claimed as distinguishing tests. If both
patches agree, submit an empty distinguishing-test module and report no
supported difference for each target rather than retain non-differentiating
assertions.

## difftest results

The initial three diagnostic tests asserted outputs observed on the base commit.
All passed on base and failed identically on both patches. After changing the
diagnostics to the observed patched results, all three passed on both patches
and failed on base. difftest reported zero differing outcomes and no validity
warnings in either run.

Observed patched outputs:

- Permissions.validate with `{}` as its instance: no errors.
- Both runners with Action `['s3:GetObject', {}, 's3:Foo']`: a W3037
  diagnostic beginning `'foo' is not one of [` followed by E3510 with message
  `{} is not of type 'string'`.

Skipping the dictionary lets the Permissions generator reach the following
invalid string, whereas the baseline dictionary diagnostic interrupts the
surrounding policy validation before that later string diagnostic appears.
Both patches make exactly the same change in this case.

No qualifying distinguishing tests were found. The temporary diagnostic tests
were removed, since they distinguish the baseline from both patches, not one
patch from the other. test_diff.py intentionally contains no tests.
