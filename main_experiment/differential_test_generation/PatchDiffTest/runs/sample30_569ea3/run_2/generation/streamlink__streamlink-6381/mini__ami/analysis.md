# Behavioral comparison

The supplied patches show that Patch 1 replaces live-page room discovery with a
JSON room lookup, while retaining the old live-detail and webcast requests.
Patch 2 instead routes live and video URLs separately, validates an API status
wrapper, consumes live metadata and streams directly from that API, and supports
video-page hydration data. All tests will call the public `TikTok.streams()`
interface. No private methods or state will be accessed or replaced. HTTP is the
only mocked dependency.

## Inputs and observable differences

1. **`_get_streams` and `_get_streams_video`: video URL routing.**
   Use a valid numeric `/@alice/video/456` URL. Serve a hydration document with
   `__DEFAULT_SCOPE__.webapp.video-detail`, status zero, an author uniqueId, and
   a downloadAddr. Also serve valid live responses for Patch 1's route. Patch 2
   should expose the video's HTTP stream, whereas Patch 1 interprets this URL
   as a channel URL and returns live qualities. This exercises the video helper
   only through public stream discovery.

2. **`_get_streams_live`: live quality priority.**
   Serve live streams with an `origin` stream whose reported bitrate is lower
   than an `hd` stream. Include the same stream data in both API formats.
   Patch 1 uses the reported bitrates for all names. Patch 2 overrides origin's
   weight to the maximum integer. Public `streams()['best'].url` should therefore
   differ. This is independent of the metadata change below.

3. **`_get_streams_live`: metadata source.**
   Use a channel handle, display nickname, room ID, and stream ID that are all
   distinct. Patch 1 obtains the author from ownerInfo.nickname and retains the
   room ID. Patch 2 uses the channel handle as author and liveRoom.streamId as
   ID. Public plugin metadata after `streams()` should reveal the distinction.

4. **`_query_api`: application-level error handling.**
   Return a nonzero statusCode and a message while retaining structurally valid
   user/room and live-room data. Supply successful legacy follow-up endpoints.
   Patch 1's lookup schema ignores statusCode and should continue discovering
   streams. Patch 2's query wrapper should select the error branch and public
   stream discovery should return no streams.

These are candidate expectations derived from the patch text; assertions will
be retained only after observation with difftest. Fixtures will register both
endpoint spellings (trailing slash and no slash) and the legacy follow-ups,
avoiding any dependence on live services or missing mock registrations.

## Observed outcomes

The first difftest run confirmed all four proposed differences. All tests passed
under Patch 2. Under Patch 1, video discovery lacked the `video` key; best was
`https://media.example/hd.flv`; metadata was `('Alice Display', '123')`; and the
nonzero-status response still produced live streams. The video assertion was
then made explicit about the missing key, to report an assertion failure rather
than a KeyError. No mock misses occurred under either patch. Base-commit mock
misses are expected because the base uses the superseded live HTML lookup.
