from dynaconf import Dynaconf
from dynaconf.base import Settings
from dynaconf.loaders.env_loader import load_from_env


def test_set_trims_plain_merge_items():
    """Patch 1 trims whitespace around plain comma-separated merge items."""
    settings = Settings(environments=False, settings_files=[], load_dotenv=False)
    settings.set('ITEMS', '@merge alpha, beta ')
    assert settings.get('ITEMS') == ['alpha', 'beta']


def test_load_from_env_recognizes_indented_converter(monkeypatch):
    """Patch 1 recognizes a conversion token after comma-item whitespace."""
    settings = Settings(environments=False, settings_files=[], load_dotenv=False)
    monkeypatch.setenv('DIFFPROBE_ITEMS', '@merge alpha, @int 2')
    load_from_env(identifier='env_global', key=None, prefix='DIFFPROBE', obj=settings, silent=False)
    assert settings.get('ITEMS') == ['alpha', 2]


def test_lazysettings__getattr__whitespace_only_merge_item():
    """Patch 1 normalizes a whitespace-only merge item during lazy loading."""
    settings = Dynaconf(environments=False, settings_files=[], load_dotenv=False,
                       envvar_prefix='DIFFLAZY', ITEMS='@merge alpha,   ,beta')
    assert settings.ITEMS == ['alpha', '', 'beta']
