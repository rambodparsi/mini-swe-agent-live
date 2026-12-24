from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

from streamlink import Streamlink
from streamlink.stream.dash import DASHStream
from streamlink.stream.dash.manifest import MPD
from streamlink.utils import parse_xml


MANIFEST = """\
<MPD xmlns="urn:mpeg:dash:schema:mpd:2011"
     profiles="urn:mpeg:dash:profile:isoff-on-demand:2011"
     type="static" minBufferTime="PT1S" mediaPresentationDuration="PT10S">
  <Location>https://cdn.example/relocated/manifest.mpd</Location>
  {base_url}
  <Period start="PT0S" duration="PT10S">
    <AdaptationSet mimeType="video/mp4" contentType="video">
      <Representation id="v" bandwidth="100000" width="640" height="360" codecs="avc1.4d401e">
        <SegmentTemplate timescale="1" duration="5"
                         media="segment-$Number$.m4s" initialization="init.mp4"/>
      </Representation>
    </AdaptationSet>
  </Period>
</MPD>
"""


def test_MPD_init_location_without_baseurl():
    """Check whether the Location-derived public base URL retains its trailing slash."""
    mpd = MPD(
        parse_xml(MANIFEST.format(base_url=""), ignore_ns=True),
        url="https://origin.example/main.mpd",
        base_url="https://origin.example/",
    )
    assert mpd.base_url == "https://cdn.example/relocated"


def test_parse_manifest_relative_baseurl_after_location():
    """Check which directory a fetched manifest's relative BaseURL resolves against."""
    payload = MANIFEST.format(base_url="<BaseURL>media/</BaseURL>").encode()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/dash+xml")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    session = Streamlink()
    session.http.trust_env = False
    try:
        streams = DASHStream.parse_manifest(
            session, f"http://127.0.0.1:{server.server_port}/manifest.mpd"
        )
        assert streams["360p"].mpd.base_url == "https://cdn.example/media/"
    finally:
        session.http.close()
        server.shutdown()
        thread.join()
        server.server_close()
