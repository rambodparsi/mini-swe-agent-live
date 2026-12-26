# Patch comparison and test plan

`DASHStream.parse_manifest` calls `fetch_manifest` for a manifest URL and passes
its returned MPD parameters into the real MPD parser. Patch 1 uses the response
URL with its last path component removed and a trailing slash added as
`base_url`; Patch 2 uses the entire response URL. Both retain the complete
response URL as `url`, and both leave manifest text unchanged.

Relative paths such as `video/segment.m4s` should generally resolve identically
against these two bases. The potential differences are references which retain
the current base path, or using the base itself when no segment URL is provided.
The tests will use mocked HTTP responses only, without replacing project code.

Candidate distinguishing inputs:
1. A static video MPD with no BaseURL or segment list/template. The public
   representation segment iterator may expose the inherited base as its media
   URI: directory URL under Patch 1, full manifest URL under Patch 2.
2. A static video MPD with a query-only BaseURL (`?asset=video`). URL resolution
   should retain the directory path under Patch 1, but the manifest filename
   under Patch 2. The resulting media segment URI is observable through the
   parsed stream's public video representation.

These are hypotheses to verify with difftest before writing final assertions.

## Observed results

The real parser requires `MPD@profiles`; the final manifests include the
on-demand profile used by the existing fixture. With that valid input, difftest
observed these segment URI lists:

- No BaseURL: Patch 1 returns
  `https://example.com/channel/?token=original`; Patch 2 returns
  `https://example.com/channel/manifest.mpd?token=original`.
- Query-only representation BaseURL: Patch 1 returns
  `https://example.com/channel/?asset=video`; Patch 2 returns
  `https://example.com/channel/manifest.mpd?asset=video`.

The first final test checks inherited media fallback without an explicit URL.
The second checks resolution of an explicit relative URL which replaces the
query. Both assert the observed Patch 2 result, without implying that either
patch is correct. Both exercise parse_manifest -> fetch_manifest -> MPD parsing
and inspect only public stream/representation/segment interfaces. HTTP is
intercepted with requests_mock; no project implementation is replaced.
