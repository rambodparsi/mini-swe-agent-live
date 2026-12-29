# Behavioral differences and public-interface test plan

This analysis uses the supplied diffs, not inspection of repository source.
All tests will construct TikTok with a Streamlink session and call its public
streams() method. HTTP responses will be supplied by requests_mock; project
methods and attributes will not be replaced or accessed privately.

## Call relationships

Patch 1 retains the original _get_streams implementation except for discovery
of the room ID. It consumes data.user.roomId from the room API, then requests
live/detail and webcast/room/info. It does not define _query_api,
_get_streams_live or _get_streams_video.

Patch 2 dispatches _get_streams by URL matcher. Live URLs call
_get_streams_live, which calls _query_api. Video URLs call _get_streams_video
and parse the page's universal rehydration JSON. Thus the new helper methods
can be covered through streams(), without checking whether private methods
exist or invoking them directly.

## Distinguishing inputs

1. A live API response containing both data.user.roomId and a successful
   statusCode/data.liveRoom payload is accepted by both versions. Supply
   old detail/webcast endpoints too. Distinct rendition URLs in the old
   and new payloads reveal which live pipeline is used. This covers
   _get_streams, _query_api, and _get_streams_live.
2. A live response with nonzero statusCode and a message, but also a usable
   data.user.roomId, is handled as a graceful API error by Patch 2.
   Patch 1 ignores statusCode/message and continues into the old endpoints.
   Giving those endpoints a valid stream exposes this difference via the
   returned stream dictionary. This independently covers _query_api's error
   branch (and its live caller and dispatcher).
3. A recorded-video URL with valid __UNIVERSAL_DATA_FOR_REHYDRATION__ HTML
   yields a video HTTPStream in Patch 2. Patch 1 treats that URL as a live
   channel instead. Supply an empty room ID for its live lookup so its
   public result is empty rather than an incidental network exception.
   This covers _get_streams_video and the _get_streams dispatcher.

The final tests will assert only results actually observed with difftest.
Streams will be compared through public stream keys and HTTPStream.to_url().
No real network requests, clock-dependent data or shared quality mutations
are needed: one fixed rendition is used for each live fixture.

## Observed results

Diagnostic difftest runs observed these public results:

- Successful live lookup: Patch 1 returns standard/legacy.flv, Patch 2
  returns standard/current.flv (both also have best and worst aliases).
- API error: Patch 1 returns standard/legacy.flv plus aliases; Patch 2
  returns an empty dictionary.
- Recorded video: Patch 1 returns an empty dictionary; Patch 2 returns
  video/recording.mp4 plus best and worst aliases.

Final assertions use these observed Patch 2 values. The three tests cover
separate behaviors: live source selection, API error handling, and video
extraction. Every target is reached through the public streams() method.
