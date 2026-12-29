from types import SimpleNamespace

from dynaconf import Dynaconf


def test_populate_obj_raw_dict_keyword():
    """Only Patch 1 accepts raw_dict to copy nested settings as plain containers."""
    settings = Dynaconf(
        settings_files=[], load_dotenv=False, environments=False,
        envvar_prefix="DIFF_POPULATE_RAW", PAYLOAD={"items": [{"value": 7}]},
    )
    obj = SimpleNamespace()
    settings.populate_obj(obj, keys=["PAYLOAD"], raw_dict=True)
    assert obj.PAYLOAD == {"items": [{"value": 7}]}
    assert type(obj.PAYLOAD) is dict
    assert type(obj.PAYLOAD["items"]) is list
    assert type(obj.PAYLOAD["items"][0]) is dict


def test_populate_obj_lowercase_internal_key():
    """Patch 1 lets a lowercase explicit key bypass the internal-setting filter."""
    settings = Dynaconf(
        settings_files=[], load_dotenv=False, environments=False,
        envvar_prefix="DIFF_POPULATE_FILTER",
    )
    obj = SimpleNamespace(ENVVAR_PREFIX_FOR_DYNACONF="unchanged")
    settings.populate_obj(obj, keys=["envvar_prefix_for_dynaconf"])
    assert obj.ENVVAR_PREFIX_FOR_DYNACONF == "DIFF_POPULATE_FILTER"

