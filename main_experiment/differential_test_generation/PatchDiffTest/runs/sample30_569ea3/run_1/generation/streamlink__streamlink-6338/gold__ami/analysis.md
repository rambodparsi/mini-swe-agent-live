# Patch behavior and planned probes

Patch 1 makes fetch_manifest use the entire response URL as the MPD base.
Patch 2 instead uses the response URL's directory with a trailing slash.
For ordinary relative paths these usually resolve identically, but the public
base_url itself differs when there is no BaseURL child; an empty or query-only
relative BaseURL may also expose the retained manifest filename. The parse_manifest
probe will fetch a static MPD via mocked HTTP (not mocked project code), then
observe the constructed stream's public MPD/base URL or representation URLs.

Only Patch 2 changes MPD.__init__'s Location handling: its derived directory
ends in a slash. Patch 1 leaves it without a slash. With a Location such as
https://cdn.example/live/manifest.mpd and a relative BaseURL media/, URL joining
therefore resolves to /media/ with Patch 1 versus /live/media/ with Patch 2.
A direct MPD construction with this Location and relative BaseURL should expose
the distinction through public base_url and representation segment URIs.

These are independent paths: the direct constructor test exercises Location
processing, while parse_manifest without Location exercises fetch_manifest's
returned base. Expected values will be established by execution before final
assertions are written. No project functions will be replaced and no private
attributes will be accessed.

## Observed outcomes and final coverage

- `test_MPD_init_location_relative_base_url`: the public MPD base_url is
  `https://cdn.example/media/` under Patch 1 and
  `https://cdn.example/live/media/` under Patch 2. The assertion selects Patch 2.
- `test_parse_manifest_preserves_fetched_manifest_base`: parse_manifest calls
  fetch_manifest and constructs a stream with a public mpd. With neither Location
  nor BaseURL present, mpd.base_url is
  `https://origin.example/live/manifest.mpd?token=abc` under Patch 1 and
  `https://origin.example/live/?token=abc` under Patch 2. The assertion selects
  Patch 1. This checks the fetched base directly rather than duplicating the
  Location-resolution difference.

Both outcomes were measured with difftest. The tests use static manifests and
requests_mock only for HTTP; they do not replace project code or access private
state. The constructor receives XML with namespaces stripped via the public
parse_xml option, matching the parser's accepted representation.
