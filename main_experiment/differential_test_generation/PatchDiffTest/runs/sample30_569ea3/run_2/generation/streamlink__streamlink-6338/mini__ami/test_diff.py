from streamlink.stream.dash.manifest import MPD
from streamlink.utils import parse_xml


def test_MPD_init_location_relative_baseurl_resolution():
    """Check whether Location's final directory is dropped when resolving BaseURL."""
    xml = """
    <MPD xmlns="urn:mpeg:dash:schema:mpd:2011"
         profiles="urn:mpeg:dash:profile:isoff-on-demand:2011"
         type="static" mediaPresentationDuration="PT30S" minBufferTime="PT1S">
      <Location>https://cdn.example/media/live/manifest.mpd</Location>
      <BaseURL>segments/</BaseURL>
      <Period duration="PT30S">
        <AdaptationSet mimeType="video/mp4">
          <Representation id="video" bandwidth="100000" width="320" height="180">
            <SegmentTemplate timescale="1" duration="5"
                             initialization="init.mp4" media="segment-$Number$.m4s"/>
          </Representation>
        </AdaptationSet>
      </Period>
    </MPD>
    """
    mpd = MPD(parse_xml(xml, ignore_ns=True))

    assert mpd.base_url == "https://cdn.example/media/segments/"
