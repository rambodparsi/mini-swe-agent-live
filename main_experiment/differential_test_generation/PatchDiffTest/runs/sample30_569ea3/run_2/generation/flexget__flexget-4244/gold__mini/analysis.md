# Behavioral analysis (before writing tests)

The patches are independent changes: Patch 1 retains single-occurrence quality
removal and adds a configurable episode-backfill cap (default 25); Patch 2
retains unlimited backfilling and removes all occurrences of each matched
quality component.

## Quality.__init__
Construction calls parse, which calls QualityComponent.matches. Public
`clean_text` retains repeated markers under Patch 1 and removes them under
Patch 2. For example, `Movie.720p.720p.HDTV` should expose the distinction
without changing the selected resolution/source. Repeated aliases and repeated
multi-token components are other possible input classes.

## task.wrapper / Task.execute
Executing a task configured with next_series_episodes reaches on_task_input.
Seed the series history through a normal series task with a downloaded episode
and a later downloaded episode in the same season. With backfill enabled, a gap
of more than 25 missing episodes is suppressed only by Patch 1; the ordinary
next episode remains emitted. A smaller gap with an explicitly smaller
backfill_limit is a separate configuration behavior: Patch 1 accepts the option
and limits backfill, whereas Patch 2 does not recognize that option.
Use execute_task and task entries rather than invoking plugin internals.

## Quality.__eq__
String comparisons construct another Quality and therefore reach matches.
Removing repeated quality markers changes clean_text, but appears not to
change the recognized component tuple used in equality. No distinguishing
input is established yet. Check repeated aliases and overlapping component
names experimentally; do not claim a difference merely because matches was
called.

## ParserGuessit.parse_movie
The parser uses GuessIt's normalized quality fields to construct Quality.
Repeated filename markers may be deduplicated by GuessIt, so the direct
Quality.clean_text distinction does not automatically propagate. Probe
repeated resolution, source, codec, color and audio markers and examine the
public result quality, including its clean_text. If normalized inputs eliminate
all relevant repetition, report no demonstrated difference rather than mock
project parsing code.

All assertions in the final tests will use observed public results. Subsequent
experimental findings will be appended here.

## Initial runtime findings
The base code produces `Quality('Movie.720p.720p.HDTV').clean_text ==
'Movie..720p.'`. More importantly, overlapping audio aliases invalidate the
initial equality-invariance hypothesis: `Quality('DTS-HD DTS-HD').name` is
`dts`, whereas a single `DTS-HD` is `dtshd`. After the first DTS-HD occurrence
is removed, the later DTS matcher sees the second occurrence. Removing all
DTS-HD occurrences should prevent this fallback. Compare the repeated-marker
string against `Quality('dtshd')` through public equality.

GuessIt experiments so far deduplicate repeated codec/source/resolution
markers. DTS-HD profiles MA and HRA still yield a single normalized `dtshd`.

## Final propagation findings and observed expectations

- Direct construction: Patch 1 yields `Movie..720p.` as clean_text for
  `Movie.720p.720p.HDTV`; Patch 2 yields `Movie...` (confirmed by difftest).
- Equality: `Quality('dtshd') == 'DTS-HD DTS-HD'` is false under Patch 1 and
  true under Patch 2. This tests audio-category fallback caused by overlapping
  DTS-HD/DTS patterns, rather than merely checking leftover text.
- Task execution: seed accepted S01E01 and S01E28, explicitly identify by
  season/episode, enable backfill, and execute once. Patch 1 emits only S01E29;
  Patch 2 emits the missing S01E02 through S01E27 as well as the next episode.
  The gap is 26, above the default limit 25. Task reruns initially obscured the
  difference: backfill entries are intentionally not carried over to reruns.
  The earlier suspicion of persistent database state was incorrect. The final
  test uses the public max_reruns setter and lock_reruns method, plus disables
  filter/output phases, to inspect the input-phase result without accepting or
  downloading generated entries. No database manipulation is necessary.
- Movie parsing DOES expose a difference for distinct normalized audio labels:
  `The.Matrix.1999.1080p.DTS.DTS-X` produces GuessIt audio_codec values DTS and
  DTS:X. Those are not deduplicated against each other. The public resulting
  quality text is `1080p   dts dts:x`. Patch 1 leaves `    dts:x` in the public
  result quality.clean_text; Patch 2 should leave `    :x`. This differs from
  repeating an identical filename marker, which GuessIt deduplicates. The
  final movie-parser test checks this externally normalized alias collision.

The final tests assert the observed Patch 1 values. All use ordinary public
constructors, operators, task execution APIs and result attributes. There is
one test per requested target and no project-code replacement or inspection.

## Final difftest verification
All four final tests pass under Patch 1 and fail under Patch 2. The task test
also fails under base (which has unlimited backfilling); the three quality
related tests pass under base. Movie parsing's Patch 2 clean_text was confirmed
as `    :x`. Difftest reported no validity warnings.
