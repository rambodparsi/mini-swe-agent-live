from streamlink.stream.dash import DASHStream


MANIFEST = '''<MPD xmlns="urn:mpeg:dash:schema:mpd:2011"
    type="static" profiles="urn:mpeg:dash:profile:isoff-on-demand:2011"
    mediaPresentationDuration="PT10S" minBufferTime="PT1S">
    <Period><AdaptationSet mimeType="video/mp4">
    <Representation id="video" bandwidth="100000" width="1280" height="720">
    {base}
    </Representation></AdaptationSet></Period></MPD>'''
URL = "https://example.com/channel/manifest.mpd?token=original"


def test_parse_manifest_inherited_media_url(session, requests_mock):
    """An unsegmented representation inherits the full response URL in Patch 2."""
    requests_mock.get(URL, text=MANIFEST.format(base=""))
    streams = DASHStream.parse_manifest(session, URL)
    assert [segment.uri for segment in streams["720p"].video_representation.segments()] == [
        "https://example.com/channel/manifest.mpd?token=original",
    ]


def test_parse_manifest_query_only_base_url(session, requests_mock):
    """A query-only BaseURL preserves the manifest filename only in Patch 2."""
    requests_mock.get(URL, text=MANIFEST.format(base="<BaseURL>?asset=video</BaseURL>"))
    streams = DASHStream.parse_manifest(session, URL)
    assert [segment.uri for segment in streams["720p"].video_representation.segments()] == [
        "https://example.com/channel/manifest.mpd?asset=video",
    ]
