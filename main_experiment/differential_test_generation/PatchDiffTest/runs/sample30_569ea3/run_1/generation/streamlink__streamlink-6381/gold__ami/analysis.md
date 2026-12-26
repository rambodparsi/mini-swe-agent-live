# Semantic comparison

The supplied patches contain identical added and removed Python code. Their differences are confined to Git index identifiers and unified-diff hunk headings (including contextual function labels and line numbers). These are patch metadata, not executable Python. Neither patch is assumed correct.

## Per-target analysis

### src/streamlink/plugins/tiktok.py - TikTok::_query_api
Both implementations remove the caller-provided schema from keyword arguments, request and validate JSON with the same success/error alternatives, log the same error on failure, and return the same data on success. This helper is reached through public stream discovery for live URLs. Successful responses, API error messages (including empty messages), invalid responses, and transport failures cannot reveal a difference: the implementations and validation schemas are identical.

### src/streamlink/plugins/tiktok.py - TikTok::_get_streams_live
Both implementations derive the author from the same URL match and invoke `_query_api` with identical URL, parameters, headers, and schema. Both assign the same metadata, handle offline and inaccessible streams identically, construct the same HTTP streams, and update the same quality weights, including the origin weight. Public stream discovery with online, offline, missing-stream-data, or API-error responses therefore cannot distinguish them.

### src/streamlink/plugins/tiktok.py - TikTok::_get_streams_video
Both implementations set the same ID, fetch the same page, parse the same rehydration script with identical validation, and handle absent data and error messages identically. Successful parsing assigns the same author and returns the same video HTTP stream. Public stream discovery with a valid video page, absent script, error status, or malformed data cannot distinguish them.

### src/streamlink/plugins/tiktok.py - TikTok::_get_streams
The URL matchers and dispatch implementation are identical. Public stream discovery selects the same live or video branch for any matched URL, and both branches have identical implementations and dependencies. Live channel URLs, live URLs, video URLs, and unmatched inputs offer no semantic distinction.

## Test decision

There are no differing behaviors and thus no revealing inputs among the supplied targets. Writing a test that passes under exactly one patch would require relying on nonsemantic artifacts or violating the public-interface restrictions. The test file is intentionally empty rather than containing duplicated common-behavior tests or an invented distinguishing assertion. Run difftest to record that there are no distinguishing tests to execute.
