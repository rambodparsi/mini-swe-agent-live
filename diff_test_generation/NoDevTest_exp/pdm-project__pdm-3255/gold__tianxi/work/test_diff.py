"""Check observable proxy-map initialization in PDMPyPIClient subclasses."""

import httpx
import pytest

from pdm.models.session import PDMPyPIClient


class RecordingClient(PDMPyPIClient):
    """A client subclass that audits assignments to its proxy configuration."""

    def __init__(self, **kwargs):
        self.proxy_assignments = []
        super().__init__(**kwargs)

    def __setattr__(self, name, value):
        if name == "_proxy_map":
            self.proxy_assignments.append(tuple(key.pattern for key in value))
        super().__setattr__(name, value)


@pytest.fixture
def proxy_configuration(monkeypatch):
    # Deliberately put the catch-all before the more specific patterns.
    proxies = {
        "all://": httpx.Proxy("http://proxy.example:8080"),
        "https://": httpx.Proxy("http://secure-proxy.example:8080"),
        "https://packages.example": None,
    }
    monkeypatch.setattr(
        PDMPyPIClient,
        "_get_proxy_map",
        lambda self, *args, **kwargs: proxies.copy(),
    )
    return ("https://packages.example", "https://", "all://")


def test_proxy_configuration_is_assigned_once(proxy_configuration):
    with RecordingClient(
        sources=[], transport=httpx.MockTransport(lambda request: httpx.Response(200)), trust_env=False
    ) as client:
        assert len(client.proxy_assignments) == 1
        assert client.proxy_assignments[-1] == proxy_configuration


def test_every_published_proxy_configuration_is_priority_sorted(proxy_configuration):
    with RecordingClient(
        sources=[], transport=httpx.MockTransport(lambda request: httpx.Response(200)), trust_env=False
    ) as client:
        assert all(snapshot == proxy_configuration for snapshot in client.proxy_assignments)
        assert tuple(key.pattern for key in client._proxy_map) == proxy_configuration
