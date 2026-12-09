from itertools import permutations

import httpx
import pytest

from pdm.models.session import PDMPyPIClient


@pytest.mark.parametrize(
    'patterns',
    list(permutations(('all://', 'https://', 'https://aa.example', 'https://bb.example')))
    + [
        ('all://', 'https://aa.example', 'https://aa.example:8443'),
        ('https://aa.example:8443', 'https://aa.example', 'all://'),
        (),
    ],
)
def test_proxy_map_specificity_and_stable_ties(monkeypatch, patterns):
    # Distinct Proxy instances also ensure sorting never needs to order values.
    proxies = {
        pattern: httpx.Proxy('http://localhost:8080') if i % 2 else None
        for i, pattern in enumerate(patterns)
    }
    monkeypatch.setattr(
        PDMPyPIClient,
        '_get_proxy_map',
        lambda self, *args, **kwargs: proxies.copy(),
    )
    from httpx._utils import URLPattern

    expected = sorted(patterns, key=lambda pattern: URLPattern(pattern).priority)
    with PDMPyPIClient(
        sources=[], transport=httpx.MockTransport(lambda request: httpx.Response(200)), trust_env=False
    ) as client:
        assert [pattern.pattern for pattern in client._proxy_map] == expected
        assert all(proxy is proxies[pattern.pattern] for pattern, proxy in client._proxy_map.items())
