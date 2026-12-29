import json
import re

import requests_mock

from streamlink import Streamlink
from streamlink.plugins.tiktok import TikTok


LIVE_API = re.compile(r"https://www\.tiktok\.com/api-live/user/room/?(?:\?.*)?$")


def stream_data(url):
    return json.dumps({"data": {"standard": {"main": {
        "flv": url,
        "sdk_params": json.dumps({"vbitrate": 800000}),
    }}}})


def old_live_endpoints(http):
    http.get(
        "https://www.tiktok.com/api/live/detail/?aid=1988&roomID=123",
        json={"status_code": 0, "LiveRoomInfo": {
            "status": 2, "title": "Live title", "ownerInfo": {"nickname": "Host"},
        }},
    )
    http.get(
        "https://webcast.tiktok.com/webcast/room/info/?aid=1988&room_id=123",
        json={"data": {"stream_url": {"live_core_sdk_data": {"pull_data": {
            "stream_data": stream_data("https://media.example/legacy.flv"),
        }}}}},
    )


def test_get_streams_live_query_api_success():
    """Successful live responses select different API rendition sources."""
    with requests_mock.Mocker() as http:
        http.get(LIVE_API, json={"statusCode": 0, "data": {
            "user": {"roomId": "123"},
            "liveRoom": {"status": 2, "streamId": "456", "title": "Live title",
                         "streamData": {"pull_data": {"stream_data": stream_data(
                             "https://media.example/current.flv")}}},
        }})
        old_live_endpoints(http)
        plugin = TikTok(Streamlink(), "https://www.tiktok.com/@host/live")
        streams = plugin.streams()
        assert streams["standard"].to_url() == "https://media.example/current.flv"


def test_get_streams_live_query_api_error():
    """API error status stops Patch 2 while Patch 1 continues room lookup."""
    with requests_mock.Mocker() as http:
        http.get(LIVE_API, json={"statusCode": 10201, "message": "Unavailable",
                                 "data": {"user": {"roomId": "123"}}})
        old_live_endpoints(http)
        plugin = TikTok(Streamlink(), "https://www.tiktok.com/@host/live")
        streams = plugin.streams()
        assert streams == {}


def test_get_streams_video_rehydration():
    """Recorded video URLs yield video streams only in Patch 2."""
    url = "https://www.tiktok.com/@host/video/7654321"
    state = {"__DEFAULT_SCOPE__": {"webapp.video-detail": {
        "statusCode": 0, "itemInfo": {"itemStruct": {
            "author": {"uniqueId": "host"},
            "video": {"downloadAddr": "https://media.example/recording.mp4"},
        }},
    }}}
    html = ('<html><head><script type="application/json" '
            'id="__UNIVERSAL_DATA_FOR_REHYDRATION__">'
            + json.dumps(state) + '</script></head></html>')
    with requests_mock.Mocker() as http:
        http.get(url, text=html)
        http.get(LIVE_API, json={"data": {"user": {"roomId": ""}}})
        plugin = TikTok(Streamlink(), url)
        streams = plugin.streams()
        assert "video" in streams
        assert streams["video"].to_url() == "https://media.example/recording.mp4"
