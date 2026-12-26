import json
import re

import pytest
import requests_mock

from streamlink import Streamlink
from streamlink.plugins.tiktok import TikTok


LIVE_API = re.compile(r"https://www\.tiktok\.com/api-live/user/room(?:/)?(?:\?|$)")
DETAIL_API = re.compile(r"https://www\.tiktok\.com/api/live/detail/\?")


@pytest.fixture
def http():
    with requests_mock.Mocker() as mock:
        mock.get("https://www.tiktok.com/@alice/live", text="<html></html>")
        mock.get(DETAIL_API, json={
            "status_code": 0,
            "LiveRoomInfo": {
                "status": 4,
                "title": "Legacy offline title",
                "ownerInfo": {"nickname": "Legacy Alice"},
            },
        })
        yield mock


def test_get_streams_get_streams_video_download(http):
    """Only Patch 2 dispatches a video URL to the hydrated download address."""
    url = "https://www.tiktok.com/@alice/video/123456789"
    download = "https://media.example/video.mp4"
    hydration = {"__DEFAULT_SCOPE__": {"webapp.video-detail": {
        "statusCode": 0,
        "itemInfo": {"itemStruct": {
            "author": {"uniqueId": "alice"},
            "video": {"downloadAddr": download},
        }},
    }}}
    http.get(url, text='<script type="application/json" id="__UNIVERSAL_DATA_FOR_REHYDRATION__">'
             + json.dumps(hydration) + '</script>')
    http.get(LIVE_API, json={"data": {"user": {"roomId": "777"}}})
    plugin = TikTok(Streamlink(), url)
    streams = plugin.streams()
    assert {name: stream.to_url() for name, stream in streams.items()
            if name not in ("best", "worst")} == {"video": download}


def test_get_streams_live_flv(http):
    """Patch 2 extracts live FLV data without relying on the legacy detail endpoint."""
    flv = "https://media.example/live.flv"
    stream_data = {"data": {"standard": {"main": {
        "flv": flv, "sdk_params": json.dumps({"vbitrate": 800000}),
    }}}}
    http.get(LIVE_API, json={"statusCode": 0, "data": {
        "user": {"roomId": "777"},
        "liveRoom": {"status": 2, "streamId": "888", "title": "Live Alice",
                     "streamData": {"pull_data": {"stream_data": json.dumps(stream_data)}}},
    }})
    plugin = TikTok(Streamlink(), "https://www.tiktok.com/@alice/live")
    streams = plugin.streams()
    assert {name: stream.to_url() for name, stream in streams.items()
            if name not in ("best", "worst")} == {"standard": flv}


def test_query_api_error_message(http, caplog):
    """Only Patch 2 recognizes and logs a failed API response envelope."""
    message = "API access denied for this channel"
    http.get(LIVE_API, json={"statusCode": 123, "message": message,
                             "data": {"user": {"roomId": "777"}}})
    plugin = TikTok(Streamlink(), "https://www.tiktok.com/@alice/live")
    plugin.streams()
    assert message in caplog.text
