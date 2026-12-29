from io import BytesIO

from requests import Response
from requests.adapters import HTTPAdapter

from streamlink import Streamlink
from streamlink.stream.dash import DASHStream


def test_fetch_manifest_base_url_for_nested_manifest(monkeypatch):
    """Distinguish a directory base URL from the complete manifest response URL."""
    url = "https://media.example.test/live/main/manifest.mpd?token=abc"
    manifest = '<MPD xmlns="urn:mpeg:dash:schema:mpd:2011" />'

    def send(adapter, request, **kwargs):
        response = Response()
        response.status_code = 200
        response.url = url
        response.encoding = "utf-8"
        response.headers["Content-Type"] = "application/dash+xml"
        response.request = request
        response.raw = BytesIO(manifest.encode("utf-8"))
        return response

    monkeypatch.setattr(HTTPAdapter, "send", send)
    session = Streamlink(plugins_builtin=False)
    assert DASHStream.fetch_manifest(session, url) == (
        manifest,
        {
            "url": url,
            "base_url": "https://media.example.test/live/main/?token=abc",
        },
    )
