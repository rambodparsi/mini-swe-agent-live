import itertools

import httpx
import pytest
from httpx._utils import URLPattern

from pdm.models.session import PDMPyPIClient


@pytest.mark.parametrize(
    'patterns',
    list(itertools.permutations(('https://one.example', 'https://two.example', 'all://')))
    + [
        ('https://EXAMPLE.com', 'https://example.com', 'https://example.com:443'),
        ('all://', 'https://', 'https://example.com', 'https://example.com:8443'),
    ],
)
def test_proxy_pattern_order_and_values(monkeypatch, patterns):
    # Proxy objects deliberately do not support ordering.
    proxies = {pattern: httpx.Proxy(f'http://proxy-{i}.example:8080') for i, pattern in enumerate(patterns)}

    def get_proxy_map(self, proxy, allow_env_proxies):
        return proxies.copy() if allow_env_proxies else {}

    monkeypatch.setattr(PDMPyPIClient, '_get_proxy_map', get_proxy_map)
    with PDMPyPIClient(sources=[], transport=httpx.MockTransport(lambda request: httpx.Response(200)), trust_env=False) as client:
        expected = sorted(patterns, key=lambda pattern: URLPattern(pattern).priority)
        assert [pattern.pattern for pattern in client._proxy_map] == expected
        assert len(client._proxy_map) == len(proxies)
        assert all(value is proxies[pattern.pattern] for pattern, value in client._proxy_map.items())
