import json
import re

import requests_mock

from streamlink import Streamlink
from streamlink.plugins.tiktok import TikTok


ORIGIN = "https://media.example/origin.flv"
HD = "https://media.example/hd.flv"
VIDEO = "https://media.example/video.mp4"


def mock_responses(http, *, error=False, html="<html></html>"):
    stream_data = {
        "data": {
            "origin": {"main": {"flv": ORIGIN, "sdk_params": json.dumps({"vbitrate": 100})}},
            "hd": {"main": {"flv": HD, "sdk_params": json.dumps({"vbitrate": 200})}},
        }
    }
    pull_data = {"pull_data": {"stream_data": json.dumps(stream_data)}}
    http.get(
        re.compile(r"https://www\.tiktok\.com/api-live/user/room/?(?:\?|$)"),
        json={
            "statusCode": 42 if error else 0,
            "message": "Room unavailable" if error else "",
            "data": {
                "user": {"roomId": "12345"},
                "liveRoom": {
                    "status": 2,
                    "streamId": "67890",
                    "title": "Test broadcast",
                    "streamData": pull_data,
                },
            },
        },
    )
    http.get(
        re.compile(r"https://www\.tiktok\.com/api/live/detail/"),
        json={"status_code": 0, "LiveRoomInfo": {
            "status": 2, "title": "Test broadcast", "ownerInfo": {"nickname": "Display name"},
        }},
    )
    http.get(
        re.compile(r"https://webcast\.tiktok\.com/webcast/room/info/"),
        json={"data": {"stream_url": {"live_core_sdk_data": pull_data}}},
    )
    http.get(
        "https://www.tiktok.com/@tester/live",
        text='<html><head><meta property="al:android:url" content="snssdk1233://live?room_id=12345"></head></html>',
    )
    http.get("https://www.tiktok.com/@tester/video/98765", text=html)


def test_get_streams_get_streams_live_origin_quality():
    """Patch 2 ranks origin above a higher-bitrate live rendition."""
    with requests_mock.Mocker() as http:
        mock_responses(http)
        streams = TikTok(Streamlink(), "https://www.tiktok.com/@tester/live").streams()
        assert streams["best"].url == ORIGIN


def test_query_api_get_streams_live_error_status():
    """Patch 2 rejects an error status even when a legacy room ID is present."""
    with requests_mock.Mocker() as http:
        mock_responses(http, error=True)
        streams = TikTok(Streamlink(), "https://www.tiktok.com/@tester/live").streams()
        assert streams == {}


def test_get_streams_get_streams_video_download():
    """Patch 2 extracts a video's download instead of the channel's live feed."""
    detail = {"__DEFAULT_SCOPE__": {"webapp.video-detail": {
        "statusCode": 0,
        "itemInfo": {"itemStruct": {
            "author": {"uniqueId": "tester"},
            "video": {"downloadAddr": VIDEO},
        }},
    }}}
    html = '<html><script type="application/json" id="__UNIVERSAL_DATA_FOR_REHYDRATION__">' + json.dumps(detail) + '</script></html>'
    with requests_mock.Mocker() as http:
        mock_responses(http, html=html)
        streams = TikTok(Streamlink(), "https://www.tiktok.com/@tester/video/98765").streams()
        assert streams["best"].url == VIDEO


def test_get_streams_video_missing_hydration():
    """Patch 2 returns no video streams when the hydration script is absent."""
    with requests_mock.Mocker() as http:
        mock_responses(http)
        streams = TikTok(Streamlink(), "https://www.tiktok.com/@tester/video/98765").streams()
        assert streams == {}
