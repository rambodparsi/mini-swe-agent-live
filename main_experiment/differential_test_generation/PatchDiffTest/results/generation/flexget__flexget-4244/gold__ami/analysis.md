# Behavioral differences

The public Task.execute method reaches the `wrapper` in flexget/task.py, then the input phase and NextSeriesEpisodes.on_task_input. The wrapper itself is unchanged; differences are visible in the entries emitted during task execution.

1. With backfill enabled and no explicit limit, Patch 1 supplies a default limit of 25 and skips all missing episodes when their count exceeds that limit. Patch 2 leaves the number unrestricted. A previously downloaded late episode with more than 25 missing predecessors in its season should reveal this through emitted titles.
2. With an explicit positive limit smaller than the missing-episode count, Patch 1 skips the whole missing group, whereas Patch 2 emits the first `limit` missing episodes. A downloaded episode 8 with a limit of 2 should distinguish this from the omitted-limit case.
3. Patch 1 permits negative integers in configuration, whereas Patch 2 rejects them. This is a schema-validation difference, but tests will focus on ordinary nonnegative configurations and emitted entries rather than invalid input.

For both backfill cases, the next episode after an already downloaded latest episode is added separately in both patches, so tests should distinguish missing predecessor entries rather than mistake that next episode for backfill.

Use the repository's existing public test configuration and series-injection helper to create downloaded history, then execute tasks through execute_task and inspect task.find_entry results. No project implementation will be replaced or inspected.

## Executed tests and observations

The final tests use self-contained YAML task configurations rather than the existing class helper. Mock input plus the series plugin and accept_all establish downloaded history. The backfill tasks set the public `max_reruns: 0` configuration so that assertions inspect the initial input-phase result, not later reruns that advance the series.

- `test_wrapper_default_backfill_limit`: seed season 2 episodes 1 and 40, then execute backfill without an explicit limit. Episode 2 is present under Patch 2 and absent under Patch 1.
- `test_wrapper_explicit_backfill_limit`: seed season 2 episodes 1 and 8, then execute backfill with limit 2. The intersection of emitted titles with missing episodes 2 through 7 is exactly episodes 2 and 3 under Patch 2, and empty under Patch 1.

The final difftest run confirms both tests pass under Patch 2 and fail under Patch 1, without validity warnings. The unpatched base rejects the explicit-limit task configuration because it does not support backfill_limit. Both tests exercise Task.execute and its wrapper through the execute_task fixture. Each test has independent database setup supplied by the repository fixtures.
