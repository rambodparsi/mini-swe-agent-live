from streamlink.stream.dash import DASHStream, MPD
from streamlink.utils.parse import parse_xml


MANIFEST = '''\
<MPD xmlns="urn:mpeg:dash:schema:mpd:2011"
     profiles="urn:mpeg:dash:profile:isoff-on-demand:2011"
     type="static" mediaPresentationDuration="PT10S" minBufferTime="PT1S">
  {extra}
  <Period duration="PT10S">
    <AdaptationSet mimeType="video/mp4">
      <Representation id="v" bandwidth="100000" width="640" height="360">
        <SegmentTemplate duration="5" timescale="1" initialization="init.mp4"
                         media="$Number$.m4s" startNumber="1"/>
      </Representation>
    </AdaptationSet>
  </Period>
</MPD>
'''


def test_MPD_init_location_relative_base_url():
    """Patch 2 retains the Location directory when resolving a relative BaseURL."""
    document = MANIFEST.format(extra=(
        '<Location>https://cdn.example/live/manifest.mpd</Location>'
        '<BaseURL>media/</BaseURL>'
    ))
    mpd = MPD(
        parse_xml(document, ignore_ns=True),
        url="https://origin.example/source/manifest.mpd",
        base_url="https://origin.example/source/",
    )
    assert mpd.base_url == "https://cdn.example/live/media/"


def test_parse_manifest_preserves_fetched_manifest_base(session, requests_mock):
    """Patch 1 retains the response filename in the parsed stream's MPD base URL."""
    url = "https://origin.example/live/manifest.mpd?token=abc"
    requests_mock.get(url, text=MANIFEST.format(extra=""))

    streams = DASHStream.parse_manifest(session, url)

    assert streams["360p"].mpd.base_url == url
