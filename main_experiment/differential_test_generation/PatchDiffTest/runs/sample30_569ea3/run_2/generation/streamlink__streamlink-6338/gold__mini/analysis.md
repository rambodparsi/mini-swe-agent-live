# DASHStream.fetch_manifest patch comparison

The public static method accepts a session, a URL or manifest string, and HTTP request arguments. For a fetched URL, both patches return the response text and a metadata dictionary containing the response URL and a base URL.

Patch 1 parses the final response URL and replaces its path with the parent directory followed by `/`. Other URL components, including the query, are preserved. Patch 2 returns the entire final response URL as `base_url`. Thus a response URL such as `https://media.example.test/live/main/manifest.mpd?token=abc` should distinguish them: Patch 1 returns `https://media.example.test/live/main/?token=abc` as the base, while Patch 2 retains the manifest filename. These values will be verified with difftest before submission.

URLs whose paths already end in `/` need not distinguish the patches. Inline manifest input does not exercise the changed HTTP-response URL calculation. No additional helper function needs to be called: fetch_manifest itself publicly returns the metadata affected by both patches.

## Planned test

`test_fetch_manifest_base_url_for_nested_manifest`: fetch a nested manifest URL with a query string using a deterministic mocked external Requests HTTP adapter. Assert the returned manifest and metadata as observed under Patch 1. This directly tests the changed public return value, without replacing any Streamlink code or making a network request. One test covers the behavioral difference without redundant cases.

## Observed verification

The final difftest run passed under Patch 1 and failed under Patch 2 (and the base commit). The asserted manifest text and complete metadata tuple were therefore observed under Patch 1. The final test uses the public Requests Response.raw stream and mocks only the external HTTPAdapter.send method. The final run emitted no validity warnings.
