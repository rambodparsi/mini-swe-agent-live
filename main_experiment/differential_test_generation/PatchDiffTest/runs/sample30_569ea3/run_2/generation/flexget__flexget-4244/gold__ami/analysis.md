# Behavioral analysis

The target `flexget/task.py - wrapper` is reached by calling `Task.execute`
through the repository's `execute_task` fixture. Task execution invokes the
input phase and thereby `NextSeriesEpisodes.on_task_input`. Tests will use
normal task configuration, inject downloaded series releases with the existing
fixture, and inspect emitted entries using `Task.find_entry`.

The supplied patches differ in these ways:

1. With backfill enabled and no explicit limit, Patch 1 supplies a limit of 25
   and skips all missing episodes when their count exceeds 25. Patch 2 has no
   default bound and emits the complete gap. Downloading S01E01 and S01E30
   leaves 28 missing episodes: an input task with `backfill: yes` and no limit
   reveals the difference in the emitted S01E02 through S01E29 entries.
2. With an explicit nonnegative limit smaller than the gap, Patch 1 skips the
   whole gap, while Patch 2 emits the first `limit` missing episodes. Downloading
   S01E01 and S01E08 and setting `backfill_limit: 2` reveals this difference:
   Patch 2 should emit S01E02 and S01E03, whereas Patch 1 skips both.
   A zero limit or a limit at least as large as the gap does not distinguish
   the patches. Next-episode emission remains independent of backfill capping.
3. Patch 1 permits negative integer limits in configuration, whereas Patch 2
   rejects them with its schema minimum of zero. This is not selected for a test:
   the nonnegative backfill configurations above already exercise the public
   execution path with inputs valid under both patches.

Each test will use isolated fixture-provided database state and a different
limit configuration. No project implementation is replaced or inspected by
the tests. Expected entry assertions will be based on difftest observations.

## Observed validation

Diagnostic difftest runs produced these episode-number lists:

- Omitted limit: Patch 1 `[31]`; Patch 2 `[2, 3, ..., 29, 31]`.
- Explicit limit 2: Patch 1 `[9]`; Patch 2 `[2, 3, 9]`.

The final tests assert these observed Patch 2 outputs, so both should pass
Patch 2 and fail Patch 1. The unpatched base rejects the task configuration
because it does not support `backfill_limit` (all tasks are schema-validated).
