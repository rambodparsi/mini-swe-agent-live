from dynaconf import LazySettings
from dynaconf.loaders.env_loader import load_from_env


def test_settings_set_trims_bare_merge_fields():
    """Distinguish trimming of leading and trailing spaces in bare merge fields."""
    settings = LazySettings(
        settings_file=[], environments=False, envvar_prefix='DIFFSET'
    )
    settings.set('ITEMS', ['seed'])

    settings.set('ITEMS', '@merge alpha , beta,gamma')

    assert settings.get('ITEMS') == ['seed', 'alpha', 'beta', 'gamma']


def test_load_from_env_recognizes_space_prefixed_converter(monkeypatch):
    """Distinguish recognition of a converter after comma-field whitespace."""
    settings = LazySettings(
        settings_file=[], environments=False, envvar_prefix='DIFFLOAD'
    )
    settings.set('ITEMS', ['seed'])
    monkeypatch.setenv('DIFFLOAD_ITEMS', '@merge alpha, @str 42,omega')

    load_from_env(
        identifier='diff', key='ITEMS', prefix='DIFFLOAD',
        obj=settings, silent=False,
    )

    assert settings.get('ITEMS') == ['seed', 'alpha', '42', 'omega']


def test_lazysettings__getattr___normalizes_whitespace_only_field(monkeypatch):
    """Distinguish empty versus whitespace-only fields during lazy env loading."""
    monkeypatch.setenv('DIFFLAZY_ITEMS', '@merge alpha,   ,omega')
    settings = LazySettings(
        settings_file=[], environments=False, envvar_prefix='DIFFLAZY'
    )

    assert settings.ITEMS == ['alpha', '', 'omega']
