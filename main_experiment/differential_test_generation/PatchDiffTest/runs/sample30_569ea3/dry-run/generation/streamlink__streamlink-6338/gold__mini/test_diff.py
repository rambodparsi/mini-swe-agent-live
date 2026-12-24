import requests_mock

from streamlink import Streamlink
from streamlink.stream.dash import DASHStream


def test_parse_manifest_inherited_representation_base_url():
    """Distinguish directory inheritance from full manifest-URL inheritance."""
    manifest = '''<MPD xmlns="urn:mpeg:dash:schema:mpd:2011"
        profiles="urn:mpeg:dash:profile:isoff-on-demand:2011"
        type="static" mediaPresentationDuration="PT10S" minBufferTime="PT1S">
      <Period>
        <AdaptationSet mimeType="video/mp4" contentType="video">
          <Representation id="video" bandwidth="100000" width="640" height="360">
            <SegmentBase indexRange="0-100">
              <Initialization range="0-50" />
            </SegmentBase>
          </Representation>
        </AdaptationSet>
      </Period>
    </MPD>'''
    with requests_mock.Mocker() as http:
        http.get('https://example.test/path/manifest.mpd', text=manifest)
        streams = DASHStream.parse_manifest(
            Streamlink(),
            'https://example.test/path/manifest.mpd',
            with_video_only=True,
        )

    stream, = streams.values()
    assert stream.video_representation.base_url == 'https://example.test/path/'
