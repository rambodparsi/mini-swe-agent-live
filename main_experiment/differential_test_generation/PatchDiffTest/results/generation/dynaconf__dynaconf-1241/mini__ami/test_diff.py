from dynaconf import Dynaconf
from dynaconf.base import Settings
from dynaconf.loaders.env_loader import load_from_env


def test_set_whitespace_only_merge_item():
    """Patch 1 turns a whitespace-only merge item into an empty string."""
    settings = Settings(environments=False, settings_files=[], load_dotenv=False)
    settings.set('ITEMS', ['seed'])
    settings.set('ITEMS', '@merge alpha, beta ,   ')
    assert settings.ITEMS[-1] == ''


def test_load_from_env_padded_merge_string(monkeypatch):
    """Patch 1 strips a padded bare string loaded from an environment variable."""
    settings = Settings(environments=False, settings_files=[], load_dotenv=False)
    settings.set('ITEMS', ['seed'])
    monkeypatch.setenv('DIFFPROBE_ITEMS', '@merge alpha, beta ')
    load_from_env(identifier='diffprobe', key='ITEMS', prefix='DIFFPROBE', obj=settings, silent=False)
    assert settings.ITEMS == ['seed', 'alpha', 'beta']


def test_lazysettings_getattr_padded_converter(monkeypatch):
    """Patch 1 activates a whitespace-prefixed converter during lazy loading."""
    monkeypatch.setenv('DIFFLAZY_ITEMS', '@merge alpha, @int 7')
    settings = Dynaconf(envvar_prefix='DIFFLAZY', environments=False, settings_files=[], load_dotenv=False)
    assert settings.ITEMS == ['alpha', 7]
