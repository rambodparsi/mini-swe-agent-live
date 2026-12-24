# Semantic comparison

The supplied patches have identical added and removed Python code. Their differences are in diff metadata (index hashes and hunk headers/context descriptions), which do not change the resulting program's behavior. Neither patch is assumed correct.

## Call relationships and input classes

The public plugin stream-discovery interface invokes `_get_streams`. Both patches give it the same named URL matchers and the same dispatch: a live match invokes `_get_streams_live`, otherwise a video match invokes `_get_streams_video`. Live discovery invokes `_query_api`; video discovery fetches and validates the page directly. All these operations and their validation schemas are identical between patches.

### `src/streamlink/plugins/tiktok.py - TikTok::_query_api`

Both implementations remove the supplied schema from keyword arguments, request JSON using the same composed validation schema, and select the same success or error branch. Successful status-zero responses return the identically validated data. Responses accepted by the message branch log the same message (including the empty-message fallback) and return None. Malformed responses encounter the same validation behavior. Request arguments are forwarded identically. No allowed input distinguishes the patches.

### `src/streamlink/plugins/tiktok.py - TikTok::_get_streams_live`

Both implementations assign the same author and make the same `_query_api` request, including URL, query parameters, Referer, and nested stream-data validation. Missing API data, offline status, missing or empty stream data, and available streams follow identical branches. Both assign the same metadata, build the same HTTP streams, store the same bitrate weights, and give origin the same maximum weight. These classes of live responses therefore cannot reveal a difference.

### `src/streamlink/plugins/tiktok.py - TikTok::_get_streams_video`

Both implementations assign the matched video ID and apply the same HTML selector and rehydration JSON validation. A missing script, an API error (including an empty status message), a malformed payload, and a successful payload all have identical outcomes. Successful payloads assign the same author and return the same video HTTP stream. No allowed video page input distinguishes the patches.

### `src/streamlink/plugins/tiktok.py - TikTok::_get_streams`

Both implementations use identical live and video matchers and identical conditional dispatch. Channel URLs, explicit live URLs, video URLs, and nonmatching inputs consequently cannot produce a patch-specific dispatch difference. Delegated behavior is also identical, as described above.

## Test decision

There is no semantic difference to test. Any deterministic public-interface test using the same external responses would observe the same behavior under both patches. The test module is intentionally empty rather than asserting a fabricated distinction or inspecting implementation details. Run difftest to record the empty collection; no behavioral assertions are claimed to have been observed.
