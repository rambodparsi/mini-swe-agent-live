# Patch differences and planned public-interface tests

All tests use `TikTok(session, url).streams()` with external HTTP responses supplied by requests-mock. No private implementation is called or replaced.

1. `_get_streams`: Patch 1 always looks up a room ID using JSON at the live-room API and continues through live detail and webcast info. Patch 2 dispatches by URL matcher to live or video handling. A profile/live URL whose API returns only `data.user.roomId` should be usable by Patch 1 (with an offline live-detail response), while Patch 2 requires a status-aware liveRoom response. This probes the changed entry-point response contract.
2. `_query_api`: This helper exists only in Patch 2 and is reached publicly through live streaming. An API response with a nonzero statusCode and a message should be logged and return no streams in Patch 2. Patch 1 instead requires `data.user.roomId` and should report invalid response data. This is distinct from the room-ID-only success input above.
3. `_get_streams_live`: Patch 2 obtains title, stream ID, and FLV quality URLs directly from `data.liveRoom`, using channel uniqueId as author. Patch 1 only extracts `data.user.roomId` from this endpoint and then queries separate endpoints. Supply a combined envelope with both user.roomId and valid liveRoom streamData, and mark the old live-detail endpoint offline. Patch 2 should expose an HTTP stream whereas Patch 1 should expose none.
4. `_get_streams_video`: Patch 2 matches a numeric video URL and parses the video download URL and author from the page's __UNIVERSAL_DATA_FOR_REHYDRATION__ JSON. Patch 1 treats the same URL as a channel/live request instead. Supply a successful video page, plus an offline legacy live lookup: Patch 2 should expose the video download stream and metadata; Patch 1 should expose no streams.

Initial probes will record actual public outcomes before assertions are selected. Tests will cover separate response/input classes and avoid depending on request counts or private state.

## Observed outcomes and selected assertions

The probes were run with difftest before choosing assertions:

- Room-ID-only API response: Patch 1 returned `{}` after reading the offline detail response; Patch 2 raised `PluginError` because the response lacked the expected status-aware envelope. The final assertion selects Patch 1's empty result.
- Structured API error: Patch 1 raised `PluginError` for the missing data key; Patch 2 returned `{}`. The final assertion selects Patch 2's empty result.
- Embedded live quality: Patch 1 returned `{}`; Patch 2 returned `standard`, `worst`, and `best` streams with URL `https://cdn.example/live.flv`. The final assertion selects the observed `standard` URL without relying on generated aliases.
- Video page: Patch 1 returned `{}`; Patch 2 returned `video`, `worst`, and `best` streams with URL `https://cdn.example/video.mp4`. The final assertion selects the observed `video` URL.

Thus each test asserts a previously observed result, uses only the public streams API, and mocks only external HTTP traffic.
