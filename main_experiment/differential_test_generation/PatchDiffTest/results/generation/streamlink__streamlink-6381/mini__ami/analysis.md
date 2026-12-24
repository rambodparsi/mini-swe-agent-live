# Semantic differences and public-interface test plan

The following analysis uses only the supplied patch text. Tests use
`TikTok(session, url).streams()` and public stream URLs; HTTP is replaced at the
external requests layer using requests-mock. No private plugin methods are called.

## Call relationships

Patch 1 retains a single `_get_streams` generator. It fetches a room ID from
`api-live/user/room/`, then uses the legacy live-detail and webcast-info endpoints.
It does this even for a URL containing `/video/<id>`, since the original matcher
accepts the channel prefix. `_query_api`, `_get_streams_live`, and
`_get_streams_video` do not exist in Patch 1.

Patch 2's `_get_streams` dispatches by URL matcher. Live URLs invoke
`_get_streams_live`, which calls `_query_api`, while video URLs invoke
`_get_streams_video`. Thus the public `streams()` interface can exercise all four
targets without directly calling private methods.

## Distinguishing inputs

1. **Live quality selection**: Return a valid response containing both the
   Patch 1 `data.user.roomId` and the Patch 2 success envelope with
   `data.liveRoom`. Supply matching legacy endpoint responses. Give `origin` a
   lower bitrate than `hd`. Patch 1 ranks by bitrate; Patch 2 explicitly gives
   `origin` maximum weight. The public `best` stream URL reveals the difference.
   This exercises dispatch, successful `_query_api`, and live stream parsing.

2. **API error envelope**: Return a nonzero `statusCode` and an error `message`,
   while retaining a usable `data.user.roomId` and valid legacy responses.
   Patch 2's `_query_api` reports failure and live extraction returns no streams;
   Patch 1 ignores the API status and continues to the legacy live endpoints.
   Observe the public streams dictionary.

3. **Video with hydration data**: Use a numeric `/video/` URL with HTML containing
   `__UNIVERSAL_DATA_FOR_REHYDRATION__` and a successful video-detail structure.
   Patch 2 returns the download URL as a `video` stream. Patch 1 instead performs
   live extraction. Valid legacy responses make this a semantic result mismatch,
   rather than a failed/unexpected network request.

4. **Video without hydration data**: Supply ordinary HTML without that script,
   and valid legacy live responses. Patch 2 returns no streams, while Patch 1
   still extracts live streams. This is a separate absence-input branch in the
   video parser, rather than another successful video case.

All responses are deterministic and local. Initial difftest runs will record
actual public values before assertions are introduced. Each final test will
assert a result observed under one patch, not assume that patch is correct.

## Observations from difftest

Before assertions were written, result probes reported:

- Live success: Patch 1 `best` = `https://media.example/hd.flv`;
  Patch 2 `best` = `https://media.example/origin.flv`.
- API error envelope: Patch 1 returned live renditions and aliases;
  Patch 2 returned `{}`.
- Successful video hydration: Patch 1 returned live renditions;
  Patch 2 returned `video`, `worst`, and `best`, all with URL
  `https://media.example/video.mp4`.
- Missing video hydration: Patch 1 returned live renditions;
  Patch 2 returned `{}`.

The final assertions select those observed Patch 2 results. A legacy live-page
HTTP fixture also supports the unpatched baseline; this is not required for the
patch distinction and does not replace any project code.
