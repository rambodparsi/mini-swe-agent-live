# Patch comparison

## Quality construction

Patch 1 changes QualityComponent.matches from removing the first match to
removing every non-overlapping match of that component. Quality.__init__ calls
parse, which searches components and retains the remaining title in the public
clean_text attribute. For `Example.720p.720p.HDTV`, Patch 1 should remove both
resolution markers; Patch 2 retains the second. Repeated source and audio
markers are another possible manifestation, but do not need a redundant test.
The absence of matches behaves identically.

## Task wrapper / next_series_episodes

Task.execute goes through the task wrapper and dispatches the input plugin.
Patch 2 alone accepts backfill_limit in the next_series_episodes configuration.
When backfill is enabled, missing episodes in a previously downloaded season
are enumerated, downloaded episode numbers removed, and the resulting list is
sliced before entries are created. A task configured with backfill_limit=1 (or
zero) distinguishes the patches already at public configuration validation:
Patch 1 rejects the option, while Patch 2 accepts it. A successful public task
execution with this configuration is a direct observable difference. A task
with downloaded episode 4 and limit 1 should additionally emit only the first
missing episode rather than every gap, if the task fixtures permit setup.
Omitting the limit preserves existing backfill behavior in both patches.

## Quality equality

Quality.__eq__ accepts a string and constructs a Quality from it, reaching the
changed matches method. Repeated independent quality markers normally affect
only clean_text, not the selected components, so equality on such strings
should be identical. Public-API experiments will check whether component
recognition changes for overlapping marker spellings before declaring this
target indistinguishable. No assertion about private state is needed.

## Movie parsing

parse_movie obtains its quality from GuessIt's recognized component data,
rather than directly parsing the full original filename as a Quality. Repeated
markers in filenames may therefore be normalized before Quality sees them.
Experiments will check both the public parsed quality and its clean_text for
repeated resolutions, source markers, and codecs. If normalization eliminates
all distinguishable effects, this target will be reported without a test.

All final assertions will be confirmed by executing the actual public APIs
under difftest. Neither patch is assumed correct.

## Confirmed equality difference

A public-API probe found an overlapping-pattern counterexample:
`Quality('hdr') == 'hdr10+ hdr10+'` is true with Patch 1 and false with Patch 2.
The HDR component can match the HDR10 portion inside each HDR10+ marker.
Removing only the first such match leaves the second full HDR10+ available for
recognition as HDR-plus; removing every match leaves only plus signs. Thus the
change can affect component selection, not only clean_text. This will receive
a separate equality test.

## Movie parsing experiments

Repeated resolutions, HDTV sources, AVC codecs, HDR10+, and AAC markers were
normalized by the parser, leaving no repeated marker in its public quality.text.
Different DTS variants were retained as distinct tokens (dts and dtshd), not
repeated matches of the same component. Camera/HD-camera, TS/HD-TS,
HDTV/AHDTV/UHDTV, WEB/WEB-DL, dimensions/resolution aliases, DTS-HD profiles,
and AAC profiles likewise showed no residual duplicate that distinguished the
patches. No semantic difference has been observed through parse_movie.

## Confirmed task execution difference

Using the public Series, Episode, and EpisodeRelease ORM models, a downloaded
S01E04 can be seeded without any network activity. A task configured for
backfill with backfill_limit=1 emits the following public all_entries titles:

- Patch 1: Example S01E01, Example S01E02, Example S01E03, Example S01E05.
- Patch 2: Example S01E01, Example S01E05.

The test will load an initially common configuration through the manager
fixture, then construct a Task with the limit included in its public config.
This avoids fixture-level schema rejection in Patch 1 and tests actual plugin
behavior through Task.execute's wrapper. The public max_reruns setting and
lock_reruns method keep the observation to the first execution: otherwise
accepted/rejected search entries cause the plugin to rerun the task and replace
the initially observed entries. ORM first_seen uses a fixed date.

## Final coverage plan

1. Quality.__init__: assert clean_text is `Example...` for
   `Example.720p.720p.HDTV` (observed only with Patch 1; Patch 2 retains
   `Example..720p.`).
2. Task wrapper: assert precisely S01E01 and S01E05 for the downloaded-S01E04
   scenario above (observed only with Patch 2). This tests both limiting missing
   episodes and leaving the ordinary next episode available in one behavior.
3. Quality.__eq__: compare HDR with the repeated HDR10+ string (true only with
   Patch 1).
4. ParserGuessit.parse_movie: no differentiating test found. The tested repeated
   markers are normalized before Quality construction, while retained distinct
   audio variants do not create repeated component matches. Neither patch
   changes movie parsing directly, and no public output difference was observed.

## Final validation

`difftest /work/test_diff.py` confirmed all three final tests distinguish the
patches. The constructor and equality tests pass only under Patch 1; the task
wrapper test passes only under Patch 2. No validity warnings were reported.
