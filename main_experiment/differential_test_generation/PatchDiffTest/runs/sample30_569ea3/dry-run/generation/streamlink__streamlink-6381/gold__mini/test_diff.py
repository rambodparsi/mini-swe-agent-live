import json

import requests_mock
from streamlink import Streamlink
from streamlink.plugins.tiktok import TikTok


ROOM = 'https://www.tiktok.com/api-live/user/room'
DETAIL = 'https://www.tiktok.com/api/live/detail/'
LIVE_URL = 'https://www.tiktok.com/@example/live'


def responses(mock, room):
    mock.get(ROOM, json=room)
    mock.get(ROOM + '/', json=room)
    mock.get(DETAIL, json={
        'status_code': 0,
        'LiveRoomInfo': {'status': 4, 'title': 'Offline', 'ownerInfo': {'nickname': 'Example'}},
    })



def test_get_streams_room_id_only():
    """A room-ID-only response is accepted by the old live lookup only."""
    with requests_mock.Mocker() as mock:
        responses(mock, {'data': {'user': {'roomId': '123'}}})
        assert TikTok(Streamlink(), LIVE_URL).streams() == {}


def test_query_api_error_message():
    """A structured API error is handled without a validation exception only by Patch 2."""
    with requests_mock.Mocker() as mock:
        responses(mock, {'statusCode': 123, 'message': 'Channel unavailable'})
        assert TikTok(Streamlink(), LIVE_URL).streams() == {}


def test_get_streams_live_embedded_quality():
    """Embedded live quality data is used instead of the offline legacy endpoint."""
    stream_data = {'data': {'standard': {'main': {
        'flv': 'https://cdn.example/live.flv',
        'sdk_params': json.dumps({'vbitrate': 800000}),
    }}}}
    room = {'statusCode': 0, 'data': {
        'user': {'roomId': '123'},
        'liveRoom': {'status': 2, 'streamId': '456', 'title': 'Live title',
                     'streamData': {'pull_data': {'stream_data': json.dumps(stream_data)}}},
    }}
    with requests_mock.Mocker() as mock:
        responses(mock, room)
        streams = TikTok(Streamlink(), LIVE_URL).streams()
        assert streams['standard'].url == 'https://cdn.example/live.flv'


def test_get_streams_video_download():
    """A video URL yields its page's download stream instead of a live lookup."""
    url = 'https://www.tiktok.com/@example/video/123456'
    data = {'__DEFAULT_SCOPE__': {'webapp.video-detail': {
        'statusCode': 0, 'itemInfo': {'itemStruct': {
            'author': {'uniqueId': 'video_author'},
            'video': {'downloadAddr': 'https://cdn.example/video.mp4'},
        }},
    }}}
    html = '<script type="application/json" id="__UNIVERSAL_DATA_FOR_REHYDRATION__">' + json.dumps(data) + '</script>'
    with requests_mock.Mocker() as mock:
        responses(mock, {'data': {'user': {'roomId': '123'}}})
        mock.get(url, text=html)
        streams = TikTok(Streamlink(), url).streams()
        assert streams['video'].url == 'https://cdn.example/video.mp4'
