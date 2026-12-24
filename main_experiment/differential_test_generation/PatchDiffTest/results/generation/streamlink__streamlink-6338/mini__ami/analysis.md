# Behavioral comparison

Both patches make the same change in DASHStream.fetch_manifest: the base URL derived from the response URL ends in a slash. That change alone cannot distinguish the patches.

Only Patch 1 changes MPD.__init__ when a Location element is present. For a Location of https://cdn.example/relocated/manifest.mpd, Patch 1 derives https://cdn.example/relocated/ whereas Patch 2 derives https://cdn.example/relocated. The public MPD.base_url property should expose this difference when there is no explicit BaseURL. A relative BaseURL should also resolve differently: media/ resolves inside relocated/ in Patch 1, but alongside relocated in Patch 2.

DASHStream.parse_manifest calls fetch_manifest and constructs an MPD. An otherwise valid video manifest with that Location and a relative BaseURL should therefore expose the same distinction in the returned stream's public manifest/representation data. Use a local HTTP server for deterministic HTTP responses, without replacing project code. Inspect public runtime attributes to choose the observable output; no source inspection is needed.

Planned tests:
- MPD.__init__: Location with a nested directory and no BaseURL, checking the public base_url.
- DASHStream.parse_manifest: fetched manifest with Location and a relative BaseURL, checking the returned stream's public MPD base_url (or resolved representation URLs if available).

All exact expected values will be checked by execution under the patches. No test will cover the identical fetch-only change as though it distinguished the patches.

# Observed results

`difftest /work/test_diff.py` ran both tests against base, Patch 1, and Patch 2, with no validity warnings.

- `test_MPD_init_location_without_baseurl`: base and Patch 2 expose `https://cdn.example/relocated`; Patch 1 exposes `https://cdn.example/relocated/`.
- `test_parse_manifest_relative_baseurl_after_location`: base and Patch 2 expose `https://cdn.example/media/` through `streams["360p"].mpd.base_url`; Patch 1 exposes `https://cdn.example/relocated/media/`.

Both tests assert the observed Patch 2 behavior, without treating either behavior as the correct specification. The first isolates direct Location directory formatting; the second checks the downstream relative URL resolution through real HTTP fetching and public stream data. The loopback server serves fixed content and makes no external network requests. Project implementation code is neither inspected nor replaced.
