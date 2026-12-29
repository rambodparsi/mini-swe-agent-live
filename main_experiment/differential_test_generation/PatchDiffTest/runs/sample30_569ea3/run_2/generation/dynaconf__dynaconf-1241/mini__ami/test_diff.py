from dynaconf import Dynaconf
from dynaconf.base import Settings
from dynaconf.loaders.env_loader import load_from_env


def test_set_merge_string_whitespace():
    """Check stripping versus preservation of whitespace in plain merge strings."""
    settings = Settings(settings_files=[], loaders=[], envvar_prefix=False)
    settings.set('ITEMS', ['seed'])
    settings.set('ITEMS', '@merge alpha, beta')
    assert settings.get('ITEMS') == ['seed', 'alpha', 'beta']


def test_load_from_env_merge_converter(monkeypatch):
    """Check recognition of a whitespace-prefixed converter in a merge fragment."""
    settings = Settings(settings_files=[], loaders=[], envvar_prefix=False)
    settings.set('ITEMS', ['seed'])
    monkeypatch.setenv('DIFF_MERGE_ITEMS', '@merge alpha, @int 7')
    load_from_env(identifier='env_global', key='ITEMS', prefix='DIFF_MERGE', obj=settings, silent=False)
    assert settings.get('ITEMS') == ['seed', 'alpha', 7]


def test_lazysettings__getattr__merge_blank_fragment():
    """Check stripping versus preservation of a whitespace-only merge fragment."""
    settings = Dynaconf(settings_files=[], loaders=[], envvar_prefix=False,
                       ITEMS='@merge alpha,   ,omega')
    assert settings.ITEMS == ['alpha', '', 'omega']
