from streamlink.session import Streamlink
from streamlink.stream.dash import DASHStream, MPD
from streamlink.utils.parse import parse_xml


def test_fetch_manifest_preserves_full_response_url(requests_mock):
    """Distinguish a full manifest base URL from a directory base URL."""
    url = "https://example.test/live/manifest.mpd?token=abc"
    requests_mock.get(url, text="<MPD/>")

    manifest, params = DASHStream.fetch_manifest(Streamlink(), url)

    assert params["base_url"] == "https://example.test/live/manifest.mpd?token=abc"


def test_MPD_init_location_resolves_relative_baseurl_in_directory():
    """Distinguish directory-relative BaseURL resolution after a Location change."""
    root = parse_xml("""
        <MPD profiles="urn:mpeg:dash:profile:isoff-on-demand:2011"
             type="static" mediaPresentationDuration="PT10S" minBufferTime="PT1S">
          <Location>https://cdn.example.test/live/updated.mpd</Location>
          <BaseURL>media/</BaseURL>
          <Period>
            <AdaptationSet mimeType="video/mp4">
              <Representation id="v" bandwidth="1000" width="640" height="360"/>
            </AdaptationSet>
          </Period>
        </MPD>
    """)

    mpd = MPD(root, url="https://example.test/original.mpd", base_url="https://example.test/")

    assert mpd.base_url == "https://cdn.example.test/live/media/"
