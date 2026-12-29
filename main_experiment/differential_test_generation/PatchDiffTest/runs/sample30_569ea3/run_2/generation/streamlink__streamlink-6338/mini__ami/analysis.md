# Patch comparison

## DASHStream.fetch_manifest
Both patches contain exactly the same change to this function: they append `/`
to the directory component of the response URL when returning `base_url`.
This function returns manifest text and URL metadata, rather than constructing
an MPD. The additional change to MPD.__init__ therefore does not distinguish
the patches through fetch_manifest itself. No differentiating test is planned
for this target.

## MPD.__init__
Only Patch 1 changes the base URL derived from an MPD Location element. For a
Location with a nonempty path, Patch 1 retains a trailing directory slash,
whereas Patch 2 leaves the directory without that slash. An absolute Location
such as https://cdn.example/media/live/manifest.mpd reveals the difference
through public base URL resolution. A relative BaseURL child can additionally
show the effect on relative URL resolution: the last directory component is
retained by Patch 1 but treated as a filename by Patch 2.

Inputs without Location do not reach the differing code. A Location with an
empty path also does not reach the changed statement. Tests will use valid
MPD XML with Location, inspecting only public properties. Runtime observations
will determine the final assertions and which distinct cases are retained.

## Verified result

The final test uses a namespace-stripped XML element from the public parse_xml
helper, a static MPD with the required profile and Period, the absolute Location
above, and a relative BaseURL of `segments/`. It reads only `mpd.base_url`.

`difftest /work/test_diff.py` observed:
- Patch 1: `https://cdn.example/media/live/segments/`.
- Patch 2: `https://cdn.example/media/segments/`.
- The test asserts the Patch 2 value and passes there, failing with Patch 1.
- No validity warnings were reported.

Only this relative-resolution test is retained: a separate test asserting the
raw directory slash would repeat the same underlying distinction. There is no
fetch_manifest test because its implementation change is identical in both
patches and the MPD constructor change is downstream of its return value.
