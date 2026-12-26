import json

import requests_mock

from streamlink import Streamlink
from streamlink.plugins.tiktok import TikTok


CHANNEL_URL = "https://www.tiktok.com/@sample"
ROOM_API = "https://www.tiktok.com/api-live/user/room"
LEGACY_URL = "https://media.example/legacy.flv"
LIVE_URL = "https://media.example/current.flv"
VIDEO_URL = "https://media.example/video.mp4"


def stream_data(url):
    return json.dumps({"data": {"source": {"main": {
        "flv": url,
        "sdk_params": json.dumps({"vbitrate": 1000000}),
    }}}})


def register_legacy(http):
    http.get("https://www.tiktok.com/api/live/detail/", json={
        "status_code": 0,
        "LiveRoomInfo": {"status": 2, "title": "Legacy live", "ownerInfo": {"nickname": "Sample"}},
    })
    http.get("https://webcast.tiktok.com/webcast/room/info/", json={
        "data": {"stream_url": {"live_core_sdk_data": {
            "pull_data": {"stream_data": stream_data(LEGACY_URL)},
        }}},
    })


def register_room(http, response):
    # The two patches differ in their trailing slash and query parameters.
    http.get(ROOM_API, json=response)
    http.get(ROOM_API + "/", json=response)
    register_legacy(http)


def test_get_streams_live_uses_room_stream_data():
    """Live extraction uses room-API stream data rather than legacy webcast data."""
    with requests_mock.Mocker() as http:
        register_room(http, {
            "statusCode": 0,
            "data": {
                "user": {"roomId": "123"},
                "liveRoom": {
                    "status": 2, "streamId": "456", "title": "Current live",
                    "streamData": {"pull_data": {"stream_data": stream_data(LIVE_URL)}},
                },
            },
        })
        streams = TikTok(Streamlink(), CHANNEL_URL + "/live").streams()
        assert streams["source"].url == LIVE_URL


def test_query_api_error_message_stops_live_extraction():
    """An API error message stops extraction even when a room ID is present."""
    with requests_mock.Mocker() as http:
        register_room(http, {
            "statusCode": 1234,
            "message": "Room unavailable",
            "data": {"user": {"roomId": "123"}},
        })
        streams = TikTok(Streamlink(), CHANNEL_URL + "/live").streams()
        assert streams == {}


def test_get_streams_video_dispatches_to_video_page():
    """A video URL yields the embedded download rather than the channel's live stream."""
    page = {"__DEFAULT_SCOPE__": {"webapp.video-detail": {
        "statusCode": 0,
        "itemInfo": {"itemStruct": {
            "author": {"uniqueId": "sample"},
            "video": {"downloadAddr": VIDEO_URL},
        }},
    }}}
    url = CHANNEL_URL + "/video/987654321"
    with requests_mock.Mocker() as http:
        register_room(http, {"data": {"user": {"roomId": "123"}}})
        http.get(url, text=(
            '<html><head><script type="application/json" '
            'id="__UNIVERSAL_DATA_FOR_REHYDRATION__">'
            + json.dumps(page) + '</script></head></html>'
        ))
        streams = TikTok(Streamlink(), url).streams()
        assert streams["best"].url == VIDEO_URL
