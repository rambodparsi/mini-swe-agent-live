from types import SimpleNamespace

from dynaconf.base import Settings


def test_populate_obj_convert_to_dict_keyword():
    """Only Patch 2 accepts the documented convert_to_dict keyword."""
    settings = Settings(
        SETTINGS_FILE_FOR_DYNACONF=[],
        ENVIRONMENTS_FOR_DYNACONF=False,
        PAYLOAD={"nested": {"value": 7}},
    )
    obj = SimpleNamespace()
    settings.populate_obj(obj, keys=["PAYLOAD"], convert_to_dict=True)
    assert type(obj.PAYLOAD) is dict
    assert type(obj.PAYLOAD["nested"]) is dict
    assert obj.PAYLOAD == {"nested": {"value": 7}}


def test_populate_obj_lowercase_internal_key():
    """Patch 2 filters internal keys after normalizing lowercase key names."""
    settings = Settings(
        SETTINGS_FILE_FOR_DYNACONF=[],
        ENVIRONMENTS_FOR_DYNACONF=False,
        ENVVAR_PREFIX_FOR_DYNACONF="DIFFTEST_POPULATE_PREFIX",
    )
    obj = SimpleNamespace()
    settings.populate_obj(obj, keys=["envvar_prefix_for_dynaconf"])
    assert not hasattr(obj, "ENVVAR_PREFIX_FOR_DYNACONF")
