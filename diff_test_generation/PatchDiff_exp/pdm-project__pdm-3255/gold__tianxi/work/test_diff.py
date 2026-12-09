"""Exercise duplicate proxy rules through publish Repository initialization.

Patch 1 collapses duplicate URLPattern keys before sorting (last rule wins).
Patch 2 sorts the uncollapsed pairs and tries to order their proxy values.
The stub deliberately supplies repeated rules; normal dict.items() does not.
"""

import httpx
import pytest

from pdm._types import RepositoryConfig
from pdm.cli.commands.publish.repository import Repository
from pdm.models.session import PDMPyPIClient


class RepeatedProxyRules(dict):
    """Controlled proxy-map input retaining repeated configuration entries."""

    def __init__(self, entries):
        super().__init__(entries)
        self.entries = entries

    def items(self):
        return iter(self.entries)


@pytest.mark.parametrize("first_is_bypass", [False, True])
def test_repository_initialization_collapses_duplicate_proxy_rules(project, monkeypatch, first_is_bypass):
    first = None if first_is_bypass else httpx.Proxy("http://first-proxy.invalid:8080")
    last = httpx.Proxy("http://last-proxy.invalid:8080")
    rules = RepeatedProxyRules([("https://", first), ("https://", last)])
    monkeypatch.setattr(PDMPyPIClient, "_get_proxy_map", lambda *args, **kwargs: rules)

    config = RepositoryConfig(
        config_prefix="repository",
        name="test",
        url="https://upload.example.org/legacy/",
        username="publisher",
        password="secret",
    )
    repository = Repository(project, config)
    try:
        assert repository.url == config.url
        assert repository._credentials_to_save is None
        assert len(repository.session._proxy_map) == 1
        assert next(iter(repository.session._proxy_map.values())) is last
    finally:
        repository.session.close()
