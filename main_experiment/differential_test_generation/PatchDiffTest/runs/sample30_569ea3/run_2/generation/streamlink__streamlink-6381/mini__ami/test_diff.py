import json

import pytest

from streamlink import Streamlink
from streamlink.plugins.tiktok import TikTok


@pytest.fixture
def live_http(requests_mock):
    stream_data = {
        "data": {
            "origin": {"main": {
                "flv": "https://media.example/origin.flv",
                "sdk_params": json.dumps({"vbitrate": 1000000}),
            }},
            "hd": {"main": {
                "flv": "https://media.example/hd.flv",
                "sdk_params": json.dumps({"vbitrate": 2000000}),
            }},
        },
    }
    encoded = json.dumps(stream_data)
    payload = {
        "statusCode": 0,
        "data": {
            "user": {"roomId": "123"},
            "liveRoom": {
                "status": 2,
                "streamId": "987",
                "title": "Example broadcast",
                "streamData": {"pull_data": {"stream_data": encoded}},
            },
        },
    }

    def register_room(response):
        for suffix in ("room", "room/"):
            requests_mock.get(
                "https://www.tiktok.com/api-live/user/" + suffix,
                json=response,
            )

    register_room(payload)
    requests_mock.get(
        "https://www.tiktok.com/api/live/detail/",
        json={"status_code": 0, "LiveRoomInfo": {
            "status": 2,
            "title": "Example broadcast",
            "ownerInfo": {"nickname": "Alice Display"},
        }},
    )
    requests_mock.get(
        "https://webcast.tiktok.com/webcast/room/info/",
        json={"data": {"stream_url": {
            "live_core_sdk_data": {"pull_data": {"stream_data": encoded}},
        }}},
    )
    return payload, register_room


def test_get_streams_get_streams_video_download(live_http, requests_mock):
    """Video URLs expose downloaded video rather than the channel's live feed."""
    url = "https://www.tiktok.com/@alice/video/456"
    hydration = {"__DEFAULT_SCOPE__": {"webapp.video-detail": {
        "statusCode": 0,
        "itemInfo": {"itemStruct": {
            "author": {"uniqueId": "alice"},
            "video": {"downloadAddr": "https://media.example/video.mp4"},
        }},
    }}}
    requests_mock.get(url, text=(
        '<html><head><script type="application/json" '
        'id="__UNIVERSAL_DATA_FOR_REHYDRATION__">'
        + json.dumps(hydration) + '</script></head></html>'
    ))
    streams = TikTok(Streamlink(), url).streams()
    assert "video" in streams
    assert streams["video"].url == "https://media.example/video.mp4"


def test_get_streams_live_origin_priority(live_http):
    """Origin outranks higher reported bitrates only with the new live implementation."""
    streams = TikTok(Streamlink(), "https://www.tiktok.com/@alice/live").streams()
    assert streams["best"].url == "https://media.example/origin.flv"


def test_get_streams_live_metadata(live_http):
    """Live metadata uses the channel handle and stream ID rather than nickname and room ID."""
    plugin = TikTok(Streamlink(), "https://www.tiktok.com/@alice/live")
    plugin.streams()
    assert (plugin.author, plugin.id) == ("alice", "987")


def test_query_api_error_status(live_http):
    """An API error message suppresses streams even when room data is present."""
    payload, register_room = live_http
    payload["statusCode"] = 42
    payload["message"] = "Live access denied"
    register_room(payload)
    plugin = TikTok(Streamlink(), "https://www.tiktok.com/@alice/live")
    assert plugin.streams() == {}
