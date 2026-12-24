# Patch behavior analysis

## Settings.populate_obj

The supplied diffs show two semantic differences:

1. **Conversion keyword name.** Patch 1 adds `raw_dict`; Patch 2 instead adds
   `convert_to_dict`. Both options otherwise select `to_dict(internal=internal)`
   as the source for population. A call with `raw_dict=True` and a nested
   dictionary/list setting should populate plain containers in Patch 1, but
   raise TypeError in Patch 2. The converse keyword would reverse the accepted
   patch; a second test of that keyword would repeat the same difference.
2. **Normalization before internal-key exclusion.** Patch 1 checks membership
   in UPPER_DEFAULT_SETTINGS before uppercasing an explicitly requested key.
   Patch 2 uppercases first. Requesting `envvar_prefix_for_dynaconf` with the
   default `internal=False` should therefore include the internal setting in
   Patch 1 and omit it in Patch 2. A preexisting destination attribute makes
   omission observable as preservation of its value. Uppercase internal keys
   and ordinary non-internal keys do not distinguish this ordering change.

Tests will exercise these through the public Settings constructor and
populate_obj method, using ordinary destination objects. Runtime probes will
establish concrete outcomes before final assertions are written.

## dynaconf.contrib.django_dynaconf_v2.load

The supplied call trace shows load calling
`lazy_settings.populate_obj(django_settings_module)` without explicit keys or
conversion options. Both patches leave the default source as the settings
object, so the keyword rename cannot affect this call. With no explicit keys,
populate_obj iterates the settings' normal canonical uppercase keys, for which
moving upperfy before internal-key exclusion has no effect. Neither patch
changes load itself. Consequently no distinguishing load test is expected:
passing an explicit lowercase key list or a populate_obj conversion option
would require changing the internal call, which would violate the public-
interface/no-replacement requirements.

## Observed runtime results

A difftest probe confirmed that Patch 1 accepts `raw_dict=True` and produces
exact built-in dict/list containers at every tested level of PAYLOAD; Patch 2
raises TypeError for that keyword. For the lowercase internal-key probe,
Patch 1 replaced the destination's `ENVVAR_PREFIX_FOR_DYNACONF` with `DYNACONF`,
whereas Patch 2 preserved the existing string `destination`. The final tests
assert these observed outcomes (conversion for Patch 1; preservation for
Patch 2), covering the two independent differences without duplicating the
keyword-renaming case.
