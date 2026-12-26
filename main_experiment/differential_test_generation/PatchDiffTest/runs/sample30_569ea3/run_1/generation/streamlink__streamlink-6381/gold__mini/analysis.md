# Semantic differences and public-interface test plan

The supplied patches show different workflows, not just different request syntax.
All tests will instantiate TikTok and call the public `streams()` method. Only
external HTTP traffic will be replaced, using requests-mock. No private methods,
private state, or project implementation replacements are needed.

## Live extraction and dispatch: `_get_streams`, `_get_streams_live`

Patch 1 obtains `data.user.roomId` from the room API, then uses the legacy
live-detail and webcast-room-info endpoints. Patch 2 dispatches a live URL to
`_get_streams_live`, obtains `data.liveRoom` from the room API, and extracts streams
there without the legacy requests. It also uses the channel as author, streamId
as ID, and special origin weighting. Patch 1 retains the legacy metadata and
weighting behavior. The test focuses on the different source of stream URLs:
a room API response can contain both user.roomId and liveRoom stream data, while
the legacy endpoints provide a different stream URL. This is accepted input for
each workflow and reveals which source the public stream result uses.

## API response handling: `_query_api`

This helper exists only in Patch 2 and is reached through public live extraction.
It validates statusCode == 0, or handles a message as an API failure. Patch 1
ignores statusCode and message if data.user.roomId is valid. A response containing
an error status/message together with a room ID, with working legacy endpoints,
therefore produces no streams in Patch 2 but live streams in Patch 1. This tests
API failure handling separately from successful live stream extraction.

## Video extraction and dispatch: `_get_streams_video`, `_get_streams`

Patch 2 recognizes /@channel/video/numeric-id URLs separately and reads the
__UNIVERSAL_DATA_FOR_REHYDRATION__ HTML script, returning a video download stream.
Patch 1's broader channel matcher accepts the same URL but runs live extraction.
Provide both a valid video page and valid live endpoint responses. The resulting
public streams then distinguish video extraction from live extraction without
relying on an absent mock, a missing private method, or a matcher implementation
inspection.

Each helper added only by Patch 2 is covered indirectly through streams(). Tests
will first be run to observe outputs, then assertions will use observed values.

## Observed results

Diagnostic difftest runs confirmed that Patch 1 returns source/best/worst streams
pointing to https://media.example/legacy.flv in all three scenarios. Patch 2
returns source/best/worst pointing to https://media.example/current.flv for the
successful live response, an empty dictionary for the API error, and
video/best/worst pointing to https://media.example/video.mp4 for the video URL.
Final assertions use only these observed public outputs. The unpatched baseline
requests the old HTML live page, which is outside the two patched workflows.
