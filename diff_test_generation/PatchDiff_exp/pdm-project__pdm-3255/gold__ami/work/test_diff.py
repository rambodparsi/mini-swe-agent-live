"""Regression checks for proxy ordering reached through Repository.__init__.

Both patches preserve unique proxy keys and stably sort URLPattern priorities.
These checks cover specificity and ties; they are expected to pass on both.
"""
import httpx
import pytest

from pdm._types import RepositoryConfig
from pdm.cli.commands.publish.repository import Repository
from pdm.models.session import PDMPyPIClient


@pytest.mark.parametrize(
    'patterns, expected',
    [
        (['all://', 'https://', 'https://upload.example.org'],
         ['https://upload.example.org', 'https://', 'all://']),
        (['https://upload.example.org', 'https://upload.example.org:8443'],
         ['https://upload.example.org:8443', 'https://upload.example.org']),
        (['https://upload.example.org/', 'https://upload.example.org'],
         ['https://upload.example.org/', 'https://upload.example.org']),
        (['https://upload.example.org', 'https://upload.example.org/'],
         ['https://upload.example.org', 'https://upload.example.org/']),
        (['all://', 'https://upload.example.org', 'https://upload.example.org/'],
         ['https://upload.example.org', 'https://upload.example.org/', 'all://']),
    ],
)
def test_repository_proxy_priority(project, monkeypatch, patterns, expected):
    proxies = {
        key: httpx.Proxy('http://proxy%d.example.org:8080' % i)
        for i, key in enumerate(patterns)
    }
    monkeypatch.setattr(
        PDMPyPIClient, '_get_proxy_map',
        lambda self, *args, **kwargs: proxies.copy(),
    )
    selected = []

    def transport_for_proxy(**kwargs):
        selected.append(kwargs['proxy'])
        return httpx.MockTransport(lambda request: httpx.Response(200))

    monkeypatch.setattr('pdm.models.session._get_transport', transport_for_proxy)
    config = RepositoryConfig(
        config_prefix='repository', name='test',
        url='https://upload.example.org:8443/legacy/',
        username='user', password='password',
    )
    repository = Repository(project, config)
    assert repository.url == config.url
    assert [key.pattern for key in repository.session._proxy_map] == expected
    assert selected == [proxies[expected[0]]]
    assert isinstance(repository.session.auth, httpx.BasicAuth)
