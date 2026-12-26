# Behavioral comparison

The supplied diffs show that Patch 1 keeps one broad channel matcher and the
existing live-only pipeline. It obtains `data.user.roomId` from the user-room
API, then reads the legacy live-detail and webcast-room endpoints. Patch 2
splits live and video matching, introduces an API response wrapper, and reads
live FLV variants directly from `data.liveRoom`.

All tests will invoke the public `TikTok(...).streams()` interface. HTTP
responses will be supplied by requests-mock, without replacing project code or
accessing private methods or attributes. No repository source inspection is
needed. These observations are based on the supplied patches; probe runs will
establish the actual output before final assertions are written.

## Target relationships and distinguishing inputs

* `_get_streams`: `Plugin.streams()` reaches this entry point. A supported
  `/@alice/video/123456789` URL is treated as a live channel by Patch 1, but
  dispatched to the video handler by Patch 2. Supply a valid video hydration
  script and an offline legacy live response. Only Patch 2 should expose a
  downloadable `video` stream.
* `_get_streams_video`: reached via that same public video URL under Patch 2.
  Its hydration script contains a successful video-detail item with author
  `alice` and a valid HTTPS download URL. Patch 1 has no corresponding handler
  and instead follows its live pipeline. This is the same observable difference
  as the video dispatch case, so a single test covers both targets.
* `_get_streams_live`: reached through a `/@alice/live` URL under Patch 2.
  Supply a successful user-room response containing both Patch 1's room ID and
  Patch 2's liveRoom data, including a nested JSON FLV variant. Supply an offline
  legacy live-detail response. Patch 2 should expose the FLV stream; Patch 1
  should return no streams. This isolates which source provides live streams.
* `_query_api`: reached by Patch 2's live handler. Supply a nonzero statusCode
  and a message, while retaining a valid `data.user.roomId`. Patch 2 should
  log the API error and stop; Patch 1 ignores the status/message, follows the
  room ID, and receives the offline legacy detail response. Check the public
  logging output for that API message, independently of successful extraction.

The video case, live-source case, and error-envelope case exercise distinct
input classes. Absent private methods in Patch 1 are not tested by attribute
existence: all distinctions are exposed through public stream retrieval.

## Observed results

The first difftest run used diagnostic exceptions to expose actual public
results. Under Patch 1, video and live cases both returned empty stream maps.
Under Patch 2, the video case returned `video`, `worst`, and `best`, all pointing
to the supplied MP4 URL, and the live case returned `standard`, `worst`, and
`best`, all pointing to the supplied FLV URL. Final stream assertions exclude
only the public quality aliases and compare the observed named stream URLs.
The failed API response returned no streams under both patches, but only
Patch 2 logged `API access denied for this channel`. The error test asserts
that observed message rather than relying on internal API calls.
