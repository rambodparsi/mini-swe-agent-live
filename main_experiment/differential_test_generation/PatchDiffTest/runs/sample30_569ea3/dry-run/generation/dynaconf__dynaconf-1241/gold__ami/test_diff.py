from dynaconf import LazySettings
from dynaconf.base import Settings
from dynaconf.loaders.env_loader import load_from_env


def test_set_trims_plain_merge_items():
    """Distinguish trimming of surrounding spaces on ordinary merge strings."""
    settings = Settings(settings_file=[], environments=False, load_dotenv=False)
    settings.set('ITEMS', '@merge alpha, beta ')
    assert settings.get('ITEMS') == ['alpha', 'beta']


def test_load_from_env_recognizes_spaced_converter(monkeypatch):
    """Distinguish recognition of an item converter after leading whitespace."""
    settings = Settings(settings_file=[], environments=False, load_dotenv=False)
    monkeypatch.setenv('DIFFPROBE_ITEMS', '@merge alpha, @str 42')
    load_from_env(
        identifier='probe', key='ITEMS', prefix='DIFFPROBE',
        obj=settings, silent=False,
    )
    assert settings.get('ITEMS') == ['alpha', '42']


def test_lazysettings_getattr_whitespace_only_merge_item():
    """Distinguish empty versus whitespace-only items during lazy initialization."""
    settings = LazySettings(
        settings_file=[], environments=False, load_dotenv=False,
        envvar_prefix=False, ITEMS='@merge alpha,   ,omega',
    )
    assert settings.ITEMS == ['alpha', '', 'omega']
