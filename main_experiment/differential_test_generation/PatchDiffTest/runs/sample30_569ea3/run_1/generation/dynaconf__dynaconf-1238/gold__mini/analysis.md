# Patch comparison

## Settings.populate_obj

Both patches optionally convert settings with `to_dict(internal=internal)` before
copying values to an object. Their merge logic is otherwise unchanged.

1. The conversion keyword is `raw_dict` in Patch 1 and `convert_to_dict` in
   Patch 2. Calling the documented Patch 1 option with nested configuration
   should populate plain dictionaries on Patch 1 and raise TypeError on Patch 2.
   One test will exercise this keyword and the resulting conversion; testing
   the reverse keyword as well would repeat the same API incompatibility.
2. Patch 1 checks internal-key exclusion before uppercasing the requested key;
   Patch 2 uppercases first. With `internal=False` and an explicit lowercase
   `merge_enabled_for_dynaconf` key, Patch 1 copies the internal setting and
   Patch 2 excludes it. The test will set that option explicitly so its value
   does not depend on the default.

## django_dynaconf_v2.load

The supplied call trace shows that the loader calls
`lazy_settings.populate_obj(django_settings_module)` without additional
arguments. Thus conversion remains disabled under both patches, and neither
renamed keyword is exposed by this call. The default key iteration uses the
settings' canonical uppercase keys, so moving uppercasing before the internal
filter has no effect there. Explicit lowercase key selection, which exposes
that difference in populate_obj, is not supplied by load. No distinguishing
loader test is currently identified; the report will record this if validation
of the direct tests does not suggest another reachable difference.

## Observed validation

`difftest /work/test_diff.py` confirmed both tests pass under Patch 1.
Under Patch 2, `raw_dict=True` raises TypeError, and selecting the lowercase
internal key leaves the destination attribute absent (AttributeError when
accessed). The base version behaves like Patch 1 for lowercase filtering but
rejects `raw_dict`. No validity warnings were reported.
