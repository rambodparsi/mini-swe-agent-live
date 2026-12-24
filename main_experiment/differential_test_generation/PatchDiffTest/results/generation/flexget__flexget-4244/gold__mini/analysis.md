# Patch comparison and test plan

Patch 1 changes next-series generation only. It supplies a default backfill limit of
25, accepts an explicit integer limit, and skips the entire missing-episode batch
when its size exceeds that limit. Patch 2 leaves backfilling unlimited. Running a
task through Task.execute (the public entry point for the wrapper target), with
backfill enabled and an already downloaded episode well beyond episode 26, should
therefore distinguish the patches. An explicit smaller limit is a separate input
class; Patch 2 may reject that new configuration option during validation.

Patch 2 changes QualityComponent.matches from removing only the first occurrence
of a component pattern to removing all occurrences in one substitution. Patch 1
retains first-occurrence removal. Quality construction runs component matching;
repeated quality markers should leave different residual text, if that text is
publicly exposed. Removing multiple matches may also affect later component
recognition when component patterns overlap. Inputs containing repeated source,
resolution, or codec markers will be investigated through Quality's public API.

Quality.__eq__ converts a string operand to Quality. It can differ only if the
changed removal affects the recognized components (residual text alone need not
participate in equality). Repeated markers with overlapping component patterns
are candidate inputs. If component identity remains identical, there is no
observable equality difference for those inputs.

ParserGuessit.parse_movie constructs a Quality from normalized guessit results,
not directly from the release title. Repeated title markers may be deduplicated
by guessit; normalized overlapping markers may still expose a difference. Probe
movie parsing through parse_movie and its public result fields. If normalization
prevents any component difference, report that target as having no demonstrated
difference rather than replacing project internals.

No project source inspection or replacement will be used. Final assertions will
be based on observations under difftest.

## Observed results

All final tests were run with difftest against both patches.

* `Quality.__init__`: constructing from `720p 720p HDTV HDTV x264 x264`
  leaves ` 720p  HDTV  x264` under Patch 1 and five spaces under Patch 2.
  The test checks public `clean_text`, independently of component equality.
* `Quality.__eq__`: `Quality('DTS-HD') == 'DTS-HD DTS-HD'` is false under
  Patch 1 and true under Patch 2. Direct construction probes showed the repeated
  input resolves to `dts` under Patch 1 and `dtshd` under Patch 2. Removing only
  the first HD marker leaves a second marker that participates in subsequent
  component matching; removing both prevents this audio downgrade.
* `task.wrapper`: Task.execute reaches the modified input plugin. Seed a learned
  S01E30 release, explicitly use `identified_by: ep`, and enable `backfill` and
  `from_start`. The 29 missing episodes exceed Patch 1's default limit of 25.
  Patch 1 emits only S01E31; Patch 2 additionally emits missing episodes starting
  with S01E01. The probe task disables learning and reruns and rejects generated
  entries using regexp, so its public rejected-entry collection exposes the
  input batch without advancing the series. The seed task uses mock_output;
  its URL is explicit and no network access is needed.
* `ParserGuessit.parse_movie`: no distinguishing input was found. Probes used
  repeated DTS-HD and DTS-HD MA markers, distinct HD profiles, mixed DTS/HD
  markers, repeated TrueHD, source aliases, codec aliases, and mixed AAC/DD
  variants in ordinary movie release titles. Both the resulting quality names
  and public residual text were identical across patches. Guessit's normalized
  quality input removes or consolidates the repetitions used by the direct
  Quality counterexamples. This is an empirical limitation, not a proof of
  equivalence for all possible movie titles. No non-distinguishing movie test
  is included in the submitted file.

Final difftest: three of three tests distinguish Patch 1 and Patch 2, with no
validity warnings. The constructor and equality tests pass Patch 2; the task
wrapper test passes Patch 1.
