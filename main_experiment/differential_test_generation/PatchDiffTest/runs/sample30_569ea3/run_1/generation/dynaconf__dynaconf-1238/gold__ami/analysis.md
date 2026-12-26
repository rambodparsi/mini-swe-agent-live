# Patch comparison

## Settings.populate_obj

Both patches retain the existing default value retrieval and merge behavior.
Their plain-dictionary conversion paths both call `to_dict(internal=internal)`
and retrieve entries from the result. They differ in the public keyword name:
Patch 1 accepts `raw_dict`, while Patch 2 accepts `convert_to_dict`. An object
populated from a nested setting with `convert_to_dict=True` should receive a
plain dictionary under Patch 2; Patch 1 should reject that keyword. This tests
the documented Patch 2 API, not signature text or implementation details.

There is also a separate filtering difference. Patch 1 checks whether a key is
an internal default setting before uppercasing it; Patch 2 uppercases first.
With `internal=False` (the default), an explicit lowercase key naming an
internal default, such as `envvar_prefix_for_dynaconf`, bypasses Patch 1's
filter but not Patch 2's. A fresh destination object and a configured prefix
make the difference observable as the presence or absence of its uppercase
attribute. Already-uppercase internal keys are filtered in both patches;
ordinary non-internal keys are unaffected by this ordering change.

## django_dynaconf_v2.load

The provided call trace shows that this loader invokes
`lazy_settings.populate_obj(django_settings_module)` without conversion options
or an explicit key list. Thus it does not reach the keyword-name difference.
The default key iteration uses the settings' stored, normalized uppercase
keys, so it also does not reach the lowercase-explicit-key difference. Neither
patch modifies the loader or changes the default conversion mode. No distinct
loader behavior is identified through this public call path; no artificial
replacement of project methods or settings containers will be used to force
one.

## Planned observations

1. A nested setting populated using `convert_to_dict=True`: successful plain
   dictionary output in Patch 2 versus an unexpected-keyword error in Patch 1.
2. Explicit lowercase internal key with `internal=False`: absent destination
   attribute in Patch 2 versus the configured prefix attribute in Patch 1.

These observations will be checked with difftest before finalizing assertions.

## Observed difftest results

Both tests passed under Patch 2. Under Patch 1, the conversion test raised
`TypeError: populate_obj() got an unexpected keyword argument 'convert_to_dict'`.
The lowercase-internal-key test failed because the destination did have
`ENVVAR_PREFIX_FOR_DYNACONF`. The unpatched baseline had the same outcomes as
Patch 1. Difftest reported no validity warnings. The final tests assert only
behavior observed in that run.
