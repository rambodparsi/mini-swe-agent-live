from types import SimpleNamespace

from dynaconf import Dynaconf


def test_populate_obj_raw_dict_conversion():
    """The plain-dict conversion keyword is raw_dict only in Patch 1."""
    settings = Dynaconf(
        settings_files=[],
        environments=False,
        load_dotenv=False,
        envvar_prefix="DIFFTEST_POPULATE",
        PAYLOAD={"nested": {"value": 7}},
    )
    obj = SimpleNamespace()

    settings.populate_obj(obj, keys=["PAYLOAD"], raw_dict=True)

    assert type(obj.PAYLOAD) is dict
    assert type(obj.PAYLOAD["nested"]) is dict
    assert obj.PAYLOAD["nested"]["value"] == 7


def test_populate_obj_lowercase_internal_key():
    """Patch 1 copies explicitly selected lowercase internal keys."""
    settings = Dynaconf(
        settings_files=[],
        environments=False,
        load_dotenv=False,
        envvar_prefix="DIFFTEST_POPULATE",
        merge_enabled=True,
    )
    obj = SimpleNamespace()

    settings.populate_obj(obj, keys=["merge_enabled_for_dynaconf"])

    assert obj.MERGE_ENABLED_FOR_DYNACONF is True
