# Behavioral differences and test plan

The tested public path is task execution (`execute_task` -> `Task.execute` -> the task `wrapper` -> input phase -> `NextSeriesEpisodes.on_task_input`). Tests will seed downloaded series episodes using the existing test helper, then inspect emitted task entries with `find_entry`.

1. **No explicit limit:** Patch 1 supplies a default limit of 25 and suppresses all missing episodes when their count exceeds 25. Patch 2 leaves the gap unlimited. Downloading S01E01 followed by S01E28 (with backfill enabled and no explicit limit) creates an internal gap of 26 missing episodes, exposing this difference.
2. **Positive explicit limit smaller than the gap:** Patch 1 suppresses the entire gap; Patch 2 emits the first `limit` missing episodes. Downloading S01E01 followed by S01E28 and configuring limit 2 exposes this difference without relying on the new default.
3. **Negative limits:** Patch 1's schema accepts negative integers, while Patch 2 rejects them. This is a separate validation difference, but the tests will focus on ordinary nonnegative configurations and the two output behaviors above.

Both patches retain next-episode generation after a downloaded latest episode. Assertions must inspect missing episodes, not merely whether the task emitted any entries. Existing project fixtures and injection helpers will be reused without replacing project code. Final assertions will be chosen from observed difftest results.

## Observed results and final setup

The standalone YAML configuration explicitly uses `identified_by: ep`. Separate mock-input tasks seed S01E01 and S01E28 through ordinary task execution. The backfill task disables the series filter so emitted candidates are not downloaded during observation, and uses the documented `max_reruns: 0` configuration plugin to retain first-pass entries rather than later-season rerun output.

Observed with difftest: without an explicit limit, Patch 1 emits only S01E29 while Patch 2 includes S01E02 and the remaining missing episodes. With limit 2, Patch 1 again emits only S01E29, whereas Patch 2 emits exactly S01E02, S01E03, and S01E29. The final tests assert these Patch 2 behaviors. All observations use task entries; no project implementations are replaced or private state inspected.
