# Patch comparison and verified tests

The patches modify independent features. Patch 1 globally substitutes every
non-overlapping regexp match in QualityComponent.matches, instead of removing
only its first match. Patch 2 retains first-match removal, adds the optional
nonnegative integer `next_series_episodes.backfill_limit` to configuration
validation, and slices the missing-episode list when that option is present.
Neither patch is assumed correct.

## Quality.__init__

The constructor calls parse, which uses QualityComponent.matches to consume
quality markers. `Quality('720p 720p HDTV').clean_text` is publicly observable:
Patch 1 produces `'  '`, while Patch 2 produces `' 720p '`. The retained test
asserts the latter, observed through difftest. This tests removal of duplicates
without relying on private parser state or on a change in quality ranking.

## Quality.__eq__

String equality constructs another Quality, so component consumption can affect
the comparison. Unlike the simple repeated-resolution example, overlapping
audio spellings change the actual quality components. With `dts-hd dts-hd`,
first-match removal leaves an occurrence available for the plain DTS regexp;
global removal consumes both DTS-HD occurrences before that later match.
Difftest verified that comparison to `Quality('dtshd')` is true with Patch 1 and
false with Patch 2. A separate probe also verified comparison to `Quality('dts')`
is true with Patch 2 and false with Patch 1. Only the former is retained, so the
tests do not duplicate the same difference.

## flexget.task.wrapper

The public execute_task fixture invokes Task.execute through its wrapper and
runs the next_series_episodes input plugin. Supplying `backfill_limit: 2` is a
configuration error under Patch 1, but the configured task executes under Patch
2 and retains the numeric option in its public config. The retained test checks
this new configuration acceptance; it deliberately does not claim to verify the
runtime slicing of backfill episodes. It requires neither downloaded history nor
assertions about episode titles, time, network access, or shared database state.

## ParserGuessit.parse_movie

This public method reaches Quality construction, but first derives normalized
quality fields from guessit rather than passing the original title to Quality.
An exploratory difftest probe passed under both patches for repeated resolutions,
repeated HDTV, AVC/x264 aliases, BluRay/BDRip aliases, repeated DTS-HD profiles,
AAC/HE-AAC, and mixed DTS-HD/DTS. It compared quality.text, quality.clean_text,
and quality.name with values first observed by execution. The repeated markers
were normalized away or became distinct non-overlapping tokens (for example,
`dtshd dts`, not the overlapping `dts-hd dts-hd` used by the equality test).
No distinguishing parse_movie input was found. No always-passing movie test is
included in the submitted test file, and this is not a claim of exhaustive
semantic equivalence for every possible movie title.

## Final verification

`difftest /work/test_diff.py` reports:

- test_Quality__init__repeated_markers: Patch 1 fails, Patch 2 passes.
- test_Quality__eq__overlapping_audio_markers: Patch 1 passes, Patch 2 fails.
- TestTask::test_wrapper_accepts_backfill_limit: Patch 1 raises ConfigError,
  Patch 2 passes.

No validity warnings were reported. The final assertions have all been observed
under the patch where their tests pass.
