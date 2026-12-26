# Patch comparison and planned public-interface checks

Patch 1 changes only next-series episode generation. It adds a default maximum
of 25 missing episodes per season and a `backfill_limit` configuration option.
When backfill is enabled, a gap larger than the limit is omitted, but the next
episode after the latest downloaded episode is still eligible. Patch 2 retains
unlimited backfill and does not introduce that option. A task with downloaded
episodes 1 and 28 in the same season should expose the default limit (26 missing
episodes); explicit small limits should expose configurable behavior. Tests will
execute tasks via the existing execute_task fixture, thereby reaching Task's
public execute method and its wrapper.

Patch 2 changes QualityComponent.matches from removing the first regex match to
removing all non-overlapping matches. Patch 1 retains first-match removal. The
Quality constructor reaches this operation while extracting quality components.
Repeated markers can therefore change public remaining text, and potentially
later components if their patterns overlap. Candidate inputs include repeated
resolution, source, codec, and audio markers, including aliases. Runtime probes
will establish actual public values before any final assertions are selected.

Quality.__eq__ parses string operands through Quality, so any difference in the
parsed components (rather than merely leftover text) could change comparisons.
Repeated markers and overlapping component names will be checked. If only
remaining text differs, equality may intentionally ignore it; this target then
needs a no-difference explanation rather than a synthetic test.

ParserGuessit.parse_movie obtains a third-party guess, flattens quality fields,
and constructs Quality from them. Repetition in the original movie filename
may be deduplicated before Quality sees it. Repeated markers and overlapping
quality labels will be probed through parse_movie; a difference in raw Quality
remaining text need not survive this normalization.

All tests will use public interfaces, without inspecting repository source or
replacing project code. Final coverage and any non-distinguishable targets will
be documented in target_report.json.

## Observed results and final test selection

- Constructor: `Quality('720p 720p HDTV HDTV x264 x264 DTS DTS').clean_text`
  is `' 720p  HDTV  x264  DTS'` with Patch 1, versus seven spaces with Patch 2.
  The constructor test checks the latter exact observed value.
- Equality: `Quality('dtshd') == 'dts-hd dts-hd'` is false with Patch 1 and
  true with Patch 2. Direct probes showed that the repeated input produces
  audio `dts` with Patch 1 and `dtshd` with Patch 2. Removing only the first
  occurrence leaves an overlapping lower-quality audio match available;
  removing every occurrence changes the selected component, not just clean_text.
- Task wrapper, default limit: injecting downloaded S01E01 and S01E28 and
  enabling backfill produces only S01E29 with Patch 1. Patch 2 produces
  S01E02 through S01E27 as well as S01E29. The task rejects generated entries
  deliberately, allowing observation through public `all_entries` without
  recording them as downloads or triggering acceptance-driven reruns.
- Task wrapper, explicit limit: `backfill_limit: 1` is supported by Patch 1.
  With downloaded episodes 1 and 4 it produces only episode 5. Patch 2 fails
  configuration validation because this option is not supported. This covers
  a separate configuration-input class from the default-limit test. The two
  task configurations are kept in separate test classes because fixture setup
  validates the complete configuration, including tasks not being executed.
- Movie parser: no distinguishing input was found. Simple repeated resolution,
  source, video-codec, and audio-codec markers produced identical names, years,
  quality names, and quality clean_text. A further 169 combinations of audio
  labels (DTS-HD, DTS-HD MA, DTS-HD HRA, DTS, DTS ES, DTS X, TrueHD, DD5.1,
  DDP5.1, AAC, FLAC, DD, AC3) also produced identical public results. In
  particular, repeated DTS-HD in a filename does not reproduce the raw Quality
  equality difference: movie parsing normalizes the markers before creating
  Quality. No artificial dependency replacement or private helper calls are
  used to force coverage for this target.

The final difftest run confirmed all four selected tests distinguish the patches.
The constructor and equality tests pass with Patch 2; the task tests pass with
Patch 1. No repository source files were inspected or modified.
