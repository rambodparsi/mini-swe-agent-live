from types import SimpleNamespace

from dynaconf.base import Settings


def test_populate_obj_convert_to_dict_keyword():
    """Patch 2 accepts convert_to_dict and exports nested mappings as plain dicts."""
    settings = Settings(
        LOADERS_FOR_DYNACONF=[],
        PAYLOAD={"child": {"value": 7}},
    )
    target = SimpleNamespace()

    settings.populate_obj(target, keys=["PAYLOAD"], convert_to_dict=True)

    assert type(target.PAYLOAD) is dict
    assert type(target.PAYLOAD["child"]) is dict
    assert target.PAYLOAD == {"child": {"value": 7}}


def test_populate_obj_lowercase_internal_key_filtering():
    """Patch 2 filters built-in keys even when keys supplies a lowercase spelling."""
    settings = Settings(
        LOADERS_FOR_DYNACONF=[],
        ENVVAR_PREFIX_FOR_DYNACONF="DIFFTEST_EXPLICIT_PREFIX",
    )
    target = SimpleNamespace()

    settings.populate_obj(target, keys=["envvar_prefix_for_dynaconf"])

    assert not hasattr(target, "ENVVAR_PREFIX_FOR_DYNACONF")
