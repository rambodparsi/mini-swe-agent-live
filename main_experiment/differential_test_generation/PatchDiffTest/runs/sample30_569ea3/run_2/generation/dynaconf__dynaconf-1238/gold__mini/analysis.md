# Patch comparison

## Settings.populate_obj

Both patches introduce an opt-in conversion through `to_dict(internal=internal)` before copying settings onto an object. The conversion and merge logic are otherwise equivalent.

1. **Different public keyword:** Patch 1 accepts `raw_dict`; Patch 2 accepts `convert_to_dict`. A call with `raw_dict=True` and a nested dictionary/list setting should populate plain containers on Patch 1 and raise TypeError on Patch 2. Conversely, `convert_to_dict=True` should be accepted only on Patch 2. One test of the former direction suffices to cover this keyword incompatibility.
2. **Normalization versus internal filtering:** Patch 1 checks an explicitly supplied key against `UPPER_DEFAULT_SETTINGS` before uppercasing it; Patch 2 uppercases first. With `internal=False` and a lowercase spelling of a default configuration key, such as `envvar_prefix_for_dynaconf`, Patch 1 should copy the value while Patch 2 should exclude it. An object with an existing sentinel attribute makes the distinction directly observable. Uppercase spellings, ordinary application settings, and `internal=True` do not distinguish this change.

## django_dynaconf_v2.load

The supplied call trace shows `load` calling `lazy_settings.populate_obj(django_settings_module)` without explicit keys or either conversion keyword. Thus conversion remains disabled under both patches. The normalization change can affect this path only if normal loading yields lowercase internal setting names in `Settings.keys()`. Public settings assignment normally normalizes those names to uppercase. A temporary Django settings module will be used to check normal loading with application settings and internal configuration. If this path has the same outcome under both patches, it will not be retained as a purported distinguishing test; the report will explain that no difference was found for this target.

## Validation plan

Use only public constructors, `populate_obj`, `DjangoDynaconf`, and resulting object attributes. Run the candidate tests with `difftest`, retain only distinguishing tests, and record observed results here. No source parsing, code replacement, or private-state access is needed.

## Observed results

`difftest` confirmed that `test_populate_obj_raw_dict_keyword` passes on Patch 1, copying the nested dict/list/dict as exact built-in types, while Patch 2 raises `TypeError: populate_obj() got an unexpected keyword argument 'raw_dict'`.

`test_populate_obj_lowercase_internal_key` passes on Patch 1, assigning `DIFF_POPULATE_FILTER`, while Patch 2 leaves the object's `unchanged` sentinel in place and fails the assertion.

The Django probe initially failed on all versions because the temporary module had not been imported before calling `DjangoDynaconf`. After importing it as in the supplied repository example, the probe passed on both patches (and the base). It verified the secret and nested application setting after loading a module that also specifies the internal environment-prefix configuration. This probe is omitted from the final suite because it does not distinguish the patches. No distinguishing input was found for `load`; its unchanged default call does not expose either changed argument name or the explicit-lowercase-key difference.
