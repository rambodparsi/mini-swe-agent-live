# Patch comparison

## Settings.populate_obj

Both patches preserve the existing population and merge behavior by default and add an optional conversion through `to_dict(internal=internal)`. Their new keyword names differ: Patch 1 accepts `raw_dict`; Patch 2 accepts `convert_to_dict`. A call using Patch 2's documented `convert_to_dict=True` option should populate an ordinary nested dictionary with Patch 2, but raise TypeError with Patch 1. A nested mapping supplied through the public Settings constructor reveals the conversion behavior as well as keyword acceptance. Testing the reverse keyword would repeat the same API difference, so it is omitted.

There is also an independent filtering difference. Patch 1 checks membership in UPPER_DEFAULT_SETTINGS before uppercasing the requested key; Patch 2 uppercases first. Passing a lowercase spelling of a built-in setting in `keys`, with the default `internal=False`, should therefore copy that setting with Patch 1 and omit it with Patch 2. An explicit `envvar_prefix_for_dynaconf` key and a configured ENVVAR_PREFIX_FOR_DYNACONF value reveal this difference without accessing private state.

## django_dynaconf_v2.load

The supplied call trace shows that load calls `lazy_settings.populate_obj(django_settings_module)` with no additional arguments. Both patches disable conversion by default, and the new keyword is not exposed at this call site. Also, population without explicit keys traverses the normalized Settings keys, rather than the explicitly lowercase key list needed for the filtering difference. Thus the changed code does not yield a distinguishing test for load through its ordinary public settings-loading inputs. No test will force this path by replacing project code or manipulating private storage.

## Planned observations

Use difftest to observe (1) nested dictionary export with convert_to_dict=True, and (2) omission of an explicitly lowercase internal key. Assertions will be retained only after observing their outcomes under the patches.

## Observed difftest results

- `test_populate_obj_convert_to_dict_keyword`: Patch 2 passed, including both exact plain-dict type assertions and the nested value assertion. Patch 1 raised TypeError for the unexpected `convert_to_dict` keyword. The base version also raised TypeError.
- `test_populate_obj_lowercase_internal_key_filtering`: Patch 2 passed, leaving the target without ENVVAR_PREFIX_FOR_DYNACONF. Patch 1 and the base version failed because the attribute was present.

These tests distinguish separate behaviors and use only public construction, method calls, and attributes of the destination object. difftest emitted no validity warnings.
