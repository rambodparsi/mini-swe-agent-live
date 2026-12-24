from io import BytesIO

from streamlink.utils import parse_xml

from requests import Response
from streamlink import Streamlink
from streamlink.stream.dash import DASHStream
from streamlink.stream.dash.manifest import MPD

MANIFEST = '''<MPD xmlns="urn:mpeg:dash:schema:mpd:2011" profiles="urn:mpeg:dash:profile:isoff-on-demand:2011" type="static" mediaPresentationDuration="PT10S" minBufferTime="PT1S">
<Period duration="PT10S"><AdaptationSet mimeType="video/mp4" contentType="video">
<Representation id="video" bandwidth="100000" width="640" height="360">
<SegmentTemplate timescale="1" duration="5" initialization="init.mp4" media="segment-$Number$.m4s"/>
</Representation></AdaptationSet></Period></MPD>'''


def test_MPD_location_directory_base_url():
    """Location retains a directory trailing slash only with Patch 2."""
    xml = MANIFEST.replace('<Period ', '<Location>https://cdn.example/updated/manifest.mpd</Location><Period ', 1)
    mpd = MPD(parse_xml(xml, ignore_ns=True), url='https://origin.example/start/manifest.mpd', base_url='https://origin.example/start/')
    assert mpd.base_url == 'https://cdn.example/updated/'


def test_parse_manifest_preserves_response_filename(monkeypatch):
    """Fetched MPD retains the response filename only with Patch 1."""
    def send(adapter, request, **kwargs):
        response = Response()
        response.status_code = 200
        response.url = request.url
        response.request = request
        response.encoding = 'utf-8'
        response.raw = BytesIO(MANIFEST.encode())
        return response

    monkeypatch.setattr('requests.adapters.HTTPAdapter.send', send)
    session = Streamlink()
    streams = DASHStream.parse_manifest(session, 'https://origin.example/start/manifest.mpd?token=abc')
    assert streams['360p'].mpd.base_url == 'https://origin.example/start/manifest.mpd?token=abc'
