# Patch behavior analysis

## MPD.__init__
Patch 1 leaves Location handling unchanged: a Location URL's last path component is removed without adding a trailing slash. Patch 2 adds that slash. A manifest containing an absolute Location such as https://cdn.example/updated/manifest.mpd should therefore expose different public base_url values. A relative BaseURL child should also resolve differently: a base ending in /updated is treated as a file, while /updated/ is treated as a directory. These are related effects, so the tests will cover just one of them rather than repeat the same difference.

## DASHStream.parse_manifest
This calls fetch_manifest when given a URL. Patch 1 supplies the full final response URL as the MPD base URL; Patch 2 supplies the parent directory with a trailing slash. Ordinary relative segment paths generally resolve identically, but public MPD base_url values differ when there is no BaseURL override. An empty or query-only BaseURL can also preserve the original manifest filename under Patch 1 while resolving against the directory under Patch 2. Tests will use an external HTTP transport stub, not replace any project code, and observe the parsed stream's public manifest/base URL or generated URLs.

Runtime probes will establish the available public interfaces and actual values before final assertions are chosen. Tests will use static manifests and URLs and no real network.

## Confirmed observations and final coverage
- `test_MPD_location_directory_base_url` constructs MPD using the public XML parser and an absolute Location. Patch 1 produces `https://cdn.example/updated`; Patch 2 produces `https://cdn.example/updated/`. The test asserts the observed Patch 2 result.
- `test_parse_manifest_preserves_response_filename` supplies a static, video-only MPD through a Requests HTTPAdapter transport stub. It observes `streams['360p'].mpd.base_url`: Patch 1 produces `https://origin.example/start/manifest.mpd?token=abc`, while Patch 2 produces `https://origin.example/start/?token=abc`. The test asserts the observed Patch 1 result. This reaches the real fetch_manifest, XML parser, MPD constructor and stream selection; no project implementation is replaced.
- No redundant segment-resolution tests are included: the two tests isolate the separate Location normalization and fetched response URL changes. Query strings are fixed input, not credentials.
