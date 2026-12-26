from dynaconf import Dynaconf
from dynaconf.loaders.env_loader import load_from_env


def test_set_strips_bare_merge_item():
    """Settings.set strips whitespace from bare comma-separated merge items."""
    settings = Dynaconf(settings_files=[], envvar_prefix="DIFF_SET_ITEMS")
    settings.set("ITEMS", ["seed"])
    settings.set("ITEMS", "@merge alpha, beta ")
    assert settings.ITEMS == ["seed", "alpha", "beta"]


def test_load_from_env_whitespace_only_merge_item(monkeypatch):
    """load_from_env turns a whitespace-only merge item into an empty string."""
    settings = Dynaconf(settings_files=[], envvar_prefix="DIFF_UNUSED_ITEMS")
    settings.set("ITEMS", ["seed"])
    monkeypatch.setenv("DIFF_LOAD_ITEMS", "@merge alpha,   ,omega")
    load_from_env(
        identifier="env_global", key=None, prefix="DIFF_LOAD", obj=settings,
        silent=False,
    )
    assert settings.ITEMS == ["seed", "alpha", "", "omega"]


def test___getattr___recognizes_padded_merge_converter(monkeypatch):
    """LazySettings.__getattr__ loads merge items with padded converter tokens."""
    monkeypatch.setenv("DIFF_LAZY_ITEMS", "@merge alpha, @str beta")
    settings = Dynaconf(settings_files=[], envvar_prefix="DIFF_LAZY")
    assert settings.ITEMS == ["alpha", "beta"]
