# Patch comparison and test plan

Patch 1 changes QualityComponent.matches from removing the first regexp match to
removing all non-overlapping matches. Patch 2 leaves quality matching unchanged
and instead introduces a nonnegative backfill_limit option, slicing the list of
missing episodes separately for each season after downloaded episodes are removed.

## Quality.__init__
Construction calls parse and component matching. Repeated recognized markers,
such as `720p 720p hdtv`, leave an extra `720p` in public clean_text with Patch 2,
but not Patch 1. A test can observe clean_text without accessing matcher internals.
Overlapping component patterns may also affect which later component is selected;
this needs runtime exploration before asserting a difference.

## Task wrapper
Task.execute goes through the wrapper and invokes next_series_episodes in its
input phase. Configuring backfill_limit is accepted only with Patch 2. A task
configured with a series and next_series_episodes using backfill and a limit can
therefore reveal schema acceptance; populated downloaded history can additionally
reveal truncation. Existing execute_task fixtures provide the public entry point.

## Quality.__eq__
Comparing a Quality to a string constructs another Quality. Merely removing extra
markers does not necessarily change equality, since clean_text does not define
quality identity. Investigate repeated markers whose regexp overlaps a later
component category. If no component selection difference is found, do not use
clean_text assertions as a substitute for testing equality.

## ParserGuessit.parse_movie
The parser builds quality from normalized GuessIt fields, not the original title.
Initial runtime probes with repeated resolution/source/codec markers showed
GuessIt deduplicates these before Quality construction. Investigate whether
multiple distinct normalized fields can overlap component patterns. If not,
report that the matching change is not observably propagated for tested inputs.

All expected assertions will be taken from runtime observations and verified
with difftest. No project code will be replaced or inspected.

# Final runtime findings

## Distinguishing tests

* `test_quality__init__removes_repeated_resolution`: `Quality('720p 720p hdtv')`
  has public `clean_text == '  '` with Patch 1, versus `' 720p '` with Patch 2.
  This directly observes constructor parsing, not the matching helper.
* `TestBackfillLimit.test_wrapper_limits_missing_episodes`: first execute a
  configured seed task with downloaded episodes S01E01 and S01E05 and explicit
  `identified_by: ep`. Construct another task through the public Task constructor
  with `backfill: True` and `backfill_limit: 2`, then call its wrapped execute
  method. Patch 1 emits S01E02, S01E03, S01E04, and S01E06. Patch 2 emits S01E02,
  S01E03, and S01E06. The next episode is not subject to the backfill cap.
  `max_reruns = 0` followed by public `lock_reruns()` ensures observations concern
  one input pass: the plugin otherwise requests further runs after acceptance.
  Constructing the task directly also avoids a fixture-level schema error under
  Patch 1, allowing the execution wrapper and input plugin to run on both sides.
  No database writes or project replacements are used in the final tests.

## Targets without a found difference

* `Quality.__eq__`: the constructor's leftover text is not itself quality
  identity. A separate exploratory difftest compared 2,601 pairs made from all
  public component names: a two-marker quality against a string with its first
  marker repeated. Every observed equality result agreed across base and both
  patches. No equality difference was found; this is not a proof for arbitrary
  strings. The final test file does not misrepresent clean_text coverage as
  equality coverage.
* `ParserGuessit.parse_movie`: GuessIt normalizes and deduplicates fields before
  Quality construction. A separate exploratory difftest compared name, year,
  quality name, quality text, and clean_text on 400 movie titles built from
  repeated and mixed resolution, source, codec, audio, and HDR markers. All
  observations agreed across base and both patches. No observable difference
  was found at this interface for these inputs. Patch 2's series input change
  does not affect movie parsing.

Both final tests passed on exactly one patch in difftest, in opposite directions.
The exploratory no-difference probes are not included in the submitted test file.
