# Behavioral differences to test

Both patches give `DASHStream.fetch_manifest` the same trailing-slash fix, so downloading a manifest without a `Location` element does not distinguish them.

Only Patch 1 also changes `MPD`'s handling of a `Location` element. For a location such as `https://cdn.example/relocated/current.mpd`, Patch 1 uses the directory URL ending in `/`; Patch 2 uses the directory URL without `/`. Consequently, relative BaseURL values resolve inside `relocated/` with Patch 1 but may replace that directory component with Patch 2.

Planned public-interface checks:
- Construct `MPD` with an absolute `Location` and a relative `BaseURL`, and inspect the public resolved BaseURL. This exercises `MPD.__init__` directly.
- Call `DASHStream.parse_manifest` using an externally supplied HTTP response containing a `Location` and relative media URLs. Inspect the returned stream's public manifest or segment URLs. This exercises fetching and the real MPD constructor together.

Boundary cases with no Location, a pathless Location, or only absolute media URLs do not distinguish the patches and will not be used as distinguishing tests.

# Observed outcomes

`difftest` confirmed these distinct observations:
- `MPD` with a relative `BaseURL` exposes `https://cdn.example/relocated/media/` under Patch 1 and `https://cdn.example/media/` under Patch 2.
- When a fetched manifest has no `BaseURL`, `DASHStream.parse_manifest` returns a video representation whose public `base_url` is `https://cdn.example/relocated/` under Patch 1 and `https://cdn.example/relocated` under Patch 2. This checks preservation of the directory delimiter, rather than relative BaseURL resolution.

The HTTP test replaces only the external requests transport using `requests_mock`; manifest fetching, parsing, MPD construction, and representation selection remain real project code.
