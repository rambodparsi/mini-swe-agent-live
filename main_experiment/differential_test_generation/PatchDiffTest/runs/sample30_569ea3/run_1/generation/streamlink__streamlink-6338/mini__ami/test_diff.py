import requests_mock
from streamlink.utils import parse_xml
from streamlink import Streamlink
from streamlink.stream.dash import DASHStream
from streamlink.stream.dash.manifest import MPD

MANIFEST = '''<MPD xmlns="urn:mpeg:dash:schema:mpd:2011" profiles="urn:mpeg:dash:profile:isoff-on-demand:2011" type="static" mediaPresentationDuration="PT6S" minBufferTime="PT1S">
<Location>https://cdn.example/relocated/current.mpd</Location>
<BaseURL>media/</BaseURL>
<Period duration="PT6S"><AdaptationSet mimeType="video/mp4" contentType="video" segmentAlignment="true">
<Representation id="v1" bandwidth="500000" width="640" height="360" codecs="avc1.42c01e">
<SegmentTemplate timescale="1" duration="2" startNumber="1" initialization="init.mp4" media="segment-$Number$.m4s"/>
</Representation></AdaptationSet></Period></MPD>'''


def test_MPD_init_location_base_url():
    """Patch 1 preserves the Location directory when resolving a relative BaseURL."""
    mpd = MPD(parse_xml(MANIFEST, ignore_ns=True), url="https://origin.example/manifests/main.mpd", base_url="https://origin.example/manifests/")
    assert mpd.base_url == "https://cdn.example/relocated/media/"


def test_parse_manifest_location_urls():
    """Patch 1 retains the trailing slash in a fetched representation's relocation base."""
    url = "https://origin.example/manifests/main.mpd"
    with requests_mock.Mocker() as http:
        http.get(url, text=MANIFEST.replace("<BaseURL>media/</BaseURL>", ""))
        streams = DASHStream.parse_manifest(Streamlink(), url)
    assert streams["360p"].video_representation.base_url == "https://cdn.example/relocated/"
