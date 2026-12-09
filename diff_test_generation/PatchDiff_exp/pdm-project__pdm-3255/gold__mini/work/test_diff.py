"""Both patches preserve proxy priority and stable ordering for valid proxy maps.

Repository.__init__ builds a PDMPyPIClient through the environment. Its
_transport_for selects the first matching entry in the ordered proxy map.
URLPattern equality uses the original string, so converting a real dict's
keys to patterns never merges entries. Sorting before or after constructing
that dictionary therefore produces the same order, including priority ties.
"""

import httpx
import pytest

from pdm._types import RepositoryConfig
from pdm.cli.commands.publish.repository import Repository
from pdm.models.session import PDMPyPIClient


@pytest.mark.parametrize(
    "patterns, expected, selected",
    [
        (
            ["all://", "https://", "https://upload.example.org"],
            ["https://upload.example.org", "https://", "all://"],
            "https://upload.example.org",
        ),
        (
            ["https://others.example.org", "https://upload.example.org", "all://"],
            ["https://others.example.org", "https://upload.example.org", "all://"],
            "https://upload.example.org",
        ),
        ([], [], None),
    ],
)
def test_repository_proxy_order(project, monkeypatch, patterns, expected, selected):
    proxies = {
        pattern: httpx.Proxy("http://proxy%d.example.org:8080" % i)
        for i, pattern in enumerate(patterns)
    }
    monkeypatch.setattr(PDMPyPIClient, "_get_proxy_map", lambda *args, **kwargs: proxies)
    chosen = []

    def transport(**kwargs):
        chosen.append(kwargs["proxy"])
        return httpx.MockTransport(lambda request: httpx.Response(200))

    monkeypatch.setattr("pdm.models.session._get_transport", transport)
    config = RepositoryConfig(
        config_prefix="repository",
        name="publish-test",
        url="https://upload.example.org/legacy/",
        username="test-user",
        password="test-password",
    )
    repository = Repository(project, config)
    assert repository.url == config.url
    assert [pattern.pattern for pattern in repository.session._proxy_map] == expected
    assert chosen == [proxies[selected] if selected is not None else None]
    assert isinstance(repository.session.auth, httpx.BasicAuth)
