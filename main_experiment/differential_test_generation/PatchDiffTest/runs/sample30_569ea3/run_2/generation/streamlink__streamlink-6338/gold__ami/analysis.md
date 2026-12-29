# Patch comparison and test plan

## DASHStream.fetch_manifest

For an HTTP manifest response, Patch 1 returns the complete final response URL
as the public metadata dictionary's `base_url`. Patch 2 removes the final path
component and adds a trailing slash, retaining the other URL components. Thus
an ordinary URL such as `https://example.test/live/manifest.mpd?token=abc`
should expose a full manifest URL in Patch 1 and a directory URL in Patch 2.
The test will mock HTTP using requests-mock, call fetch_manifest directly, and
check its returned metadata, without replacing any project implementation.
Inline XML does not take this changed HTTP path and is not a useful differential
case. A URL already ending in a slash need not differ either.

## MPD.__init__

Only Patch 2 changes this constructor. When a Location element supplies a
nonempty path, Patch 1 strips its last component without adding a trailing
slash; Patch 2 adds the slash. The resulting base influences relative BaseURL
resolution. An MPD with Location `https://cdn.example.test/live/updated.mpd`
and relative BaseURL `media/` should therefore expose a different public
`base_url`: resolution can treat `live` as a filename under Patch 1, but as a
directory under Patch 2. Constructing MPD directly with fixed URL/base_url
arguments isolates this change from fetch_manifest. This is a distinct behavior
from the fetch_manifest return-metadata test.

Without Location, the constructor itself has no patch difference for identical
arguments. Empty URL paths and absolute BaseURL values need not reveal the
Location change. Tests will focus on the two distinct cases above. Exact
assertions will be selected only after observing both patched executions.

## Observed results and selected assertions

Diagnostic executions under difftest confirmed:

- fetch_manifest: Patch 1 returns base_url
  `https://example.test/live/manifest.mpd?token=abc`; Patch 2 returns
  `https://example.test/live/?token=abc`. The final fetch test asserts the
  observed Patch 1 value.
- MPD construction with the Location and relative BaseURL above: Patch 1
  exposes `https://cdn.example.test/media/`, while Patch 2 exposes
  `https://cdn.example.test/live/media/`. The final constructor test asserts
  the observed Patch 2 value. The original URL/base_url constructor arguments
  are identical in both executions, so this is independent of fetch_manifest.

The constructor input includes required profiles and a Period containing an
AdaptationSet and Representation. Early diagnostic inputs lacking required
structure were rejected equally by all versions and are not retained as tests.
The tests read only public return values and public MPD.base_url, with HTTP
mocking limited to the external requests transport.
