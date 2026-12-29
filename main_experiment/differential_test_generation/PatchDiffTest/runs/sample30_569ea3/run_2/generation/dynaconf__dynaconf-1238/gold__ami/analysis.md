# Patch comparison

## Settings.populate_obj

Both patches preserve the default retrieval, merge, ignore, and assignment behavior for ordinary uppercase keys. Both introduce an opt-in conversion through `to_dict(internal=internal)` before looking up values.

There are two distinct observable differences:

1. **Conversion keyword:** Patch 1 exposes `raw_dict`; Patch 2 exposes `convert_to_dict`. The latter is explicitly documented in Patch 2 as requesting ordinary dictionaries instead of Box objects. A call with a nested setting and `convert_to_dict=True` should succeed under Patch 2, populate a plain dictionary, and raise TypeError under Patch 1. One test will cover this API difference; testing the inverse keyword would repeat the same difference.
2. **Filtering lowercase internal keys:** Patch 1 checks whether a requested key belongs to `UPPER_DEFAULT_SETTINGS` before normalizing it; Patch 2 normalizes first. Supplying `keys=['envvar_prefix_for_dynaconf']`, with `internal=False` (the default), should therefore populate that internal setting under Patch 1 and omit it under Patch 2. An explicit known prefix makes the input deterministic. The key-list argument is public and documented; Dynaconf's setting lookup is case-insensitive. This difference is independent of the new conversion option.

Tests will use public Settings construction, populate_obj calls, and attributes on destination objects only. Runtime observations via difftest will determine the final assertions.

## django_dynaconf_v2.load

The supplied call trace shows that load calls `lazy_settings.populate_obj(django_settings_module)` without arguments selecting keys or conversion. Neither patch changes this caller. The differently named conversion options are both false by default. The only other behavioral change is normalization before filtering: normal iteration over the settings store supplies normalized uppercase keys, so moving normalization does not change filtering in this call path. Loader kwargs configure settings, not the populate_obj invocation. There is no identified distinguishing supported input for load; no test will artificially replace the caller or settings methods to force a difference.

## Observations and final assertions

Diagnostic difftest runs observed:

- Patch 1 rejects `convert_to_dict=True` with TypeError. Patch 2 populates `{'nested': {'value': 7}}`, with both outer and nested values having exact type `dict`.
- With `ENVVAR_PREFIX_FOR_DYNACONF='DIFFTEST_POPULATE_PREFIX'` explicitly configured, Patch 1 populates that attribute when requested using a lowercase key; Patch 2 leaves the destination empty.

The final tests assert these observed Patch 2 behaviors. Both should fail under Patch 1 for separate reasons. No private project state or project replacements are used.
