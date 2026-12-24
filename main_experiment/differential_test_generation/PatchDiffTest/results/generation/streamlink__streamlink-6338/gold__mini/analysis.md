# Patch behavior analysis

`DASHStream.parse_manifest` calls `fetch_manifest` for a manifest URL and passes its URL parameters into MPD parsing. Patch 1 supplies the response URL's directory with a trailing slash as `base_url`; Patch 2 supplies the entire response URL. Both preserve the original response URL as `url`.

Ordinary nonempty relative paths should resolve identically against these two bases. Inputs that retain the base path can distinguish them: an MPD with no explicit BaseURL, an empty BaseURL (if accepted), or a query-only BaseURL such as `?media=1`. For a response URL `https://example.test/path/manifest.mpd`, Patch 1's base path is `/path/`, while Patch 2's is `/path/manifest.mpd`. Query-only BaseURL values should retain those respective paths. A manifest served from a URL ending in `/` may reveal a further difference: Patch 1 drops the final empty path component and adds it back, so these URLs should not differ.

Tests will call `parse_manifest` with actual MPD XML delivered through a mocked external HTTP transport, not replace project methods. Public returned streams and their public representation/segment interfaces will be used to observe resolved media URLs. Candidate inputs will be checked with difftest before final assertions are selected. Inline XML bypasses fetching and is not expected to distinguish these patches.

## Observed results and final selection

Probes run with `difftest` used a valid static, video-only MPD with a SegmentBase and byte-range initialization. No project methods were replaced. The manifest response was supplied using `requests_mock`, an external HTTP transport mock.

For a representation with no explicit BaseURL, the public `video_representation.base_url` was:

- Patch 1: `https://example.test/path/`
- Patch 2: `https://example.test/path/manifest.mpd`
- Base commit: `https://example.test/path`

For a representation with `<BaseURL>?media=1</BaseURL>`, the observed URLs were respectively `https://example.test/path/?media=1`, `https://example.test/path/manifest.mpd?media=1`, and `https://example.test/path?media=1`.

The final test selects only the first input class to avoid repeating the same underlying base-path retention difference. It calls the requested public `parse_manifest` entry point, exercises real fetching and MPD parsing, and asserts the observed Patch 1 representation base URL. It should pass on Patch 1 and fail on Patch 2. No claim that either patch is correct is needed.
