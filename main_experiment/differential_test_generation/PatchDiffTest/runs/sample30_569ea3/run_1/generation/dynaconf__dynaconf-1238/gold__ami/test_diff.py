from types import SimpleNamespace

from dynaconf import Dynaconf


def test_populate_obj_convert_to_dict_keyword():
    """Only Patch 2 accepts the documented convert_to_dict conversion option."""
    settings = Dynaconf(
        settings_files=[],
        environments=False,
        load_dotenv=False,
        envvar_prefix="DIFFTEST_POPULATE",
        PAYLOAD={"nested": {"answer": 42}},
    )
    obj = SimpleNamespace()

    settings.populate_obj(obj, keys=["PAYLOAD"], convert_to_dict=True)

    assert type(obj.PAYLOAD) is dict
    assert type(obj.PAYLOAD["nested"]) is dict
    assert obj.PAYLOAD["nested"]["answer"] == 42


def test_populate_obj_lowercase_internal_key_filter():
    """Patch 2 filters explicitly requested lowercase internal setting names."""
    settings = Dynaconf(
        settings_files=[],
        environments=False,
        load_dotenv=False,
        envvar_prefix="DIFFTEST_POPULATE",
    )
    obj = SimpleNamespace()

    settings.populate_obj(obj, keys=["envvar_prefix_for_dynaconf"])

    assert not hasattr(obj, "ENVVAR_PREFIX_FOR_DYNACONF")
