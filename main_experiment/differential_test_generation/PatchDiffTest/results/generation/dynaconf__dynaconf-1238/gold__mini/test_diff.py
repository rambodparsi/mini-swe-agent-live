from types import SimpleNamespace

from dynaconf.base import Settings


def test_populate_obj_raw_dict_converts_nested_containers():
    """Patch 1 accepts raw_dict and converts nested values; Patch 2 rejects it."""
    settings = Settings(
        loaders=[],
        envvar_prefix=False,
        PAYLOAD={'nested': {'answer': 42}, 'items': [{'name': 'one'}]},
    )
    obj = SimpleNamespace()

    settings.populate_obj(obj, keys=['PAYLOAD'], raw_dict=True)

    assert obj.PAYLOAD == {'nested': {'answer': 42}, 'items': [{'name': 'one'}]}
    assert type(obj.PAYLOAD) is dict
    assert type(obj.PAYLOAD['nested']) is dict
    assert type(obj.PAYLOAD['items']) is list
    assert type(obj.PAYLOAD['items'][0]) is dict


def test_populate_obj_lowercase_internal_key_is_excluded():
    """Patch 2 filters lowercase internal keys; Patch 1 overwrites the target."""
    settings = Settings(loaders=[], envvar_prefix='DIFFTEST_PREFIX')
    obj = SimpleNamespace(ENVVAR_PREFIX_FOR_DYNACONF='destination')

    settings.populate_obj(obj, keys=['envvar_prefix_for_dynaconf'])

    assert obj.ENVVAR_PREFIX_FOR_DYNACONF == 'destination'
