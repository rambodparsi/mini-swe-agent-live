# Behavioral differences and observed results

Patch 1 resolves normalized user-supplied group names back to the project's existing keys. Patch 2 normalizes supplied names without restoring the original keys before validating them against the project. Noncanonical optional-dependency keys expose this difference.

## GroupSelection.__iter__

Iteration evaluates the translated group selection.

1. With optional dependencies `{"Docs_Test": []}`, select `docs-test`, disable default and development groups. Patch 1 returns `["Docs_Test"]`; Patch 2 returns `[]` because its normalized name is not an existing project key.
2. With the same configuration, select `:all` and exclude `docs-test`. Both patches initially include the original optional key via `:all`. Patch 1 resolves the exclusion to that key and returns `[]`; Patch 2 subtracts only the normalized name and returns `["Docs_Test"]`.

A development-group production-mode probe did not distinguish the patches and was removed. The final tests do not assert a difference there.

## pdm.pytest.caller

The public `pdm` fixture invokes the CLI through `caller`. Running `lock --no-default -G docs-test` translates the selection and records the selected group names in the generated lockfile. With the optional configuration above, Patch 1 writes metadata groups `["Docs_Test"]`; Patch 2 writes `[]`. The test reads the generated TOML artifact, not implementation code.

Patch 2 additionally normalizes `GroupSelection.one()`, unlike Patch 1. The final tests focus on the requested translated-group path.

## Validation

`difftest /work/test_diff.py` confirms that all three final tests pass under Patch 1 and fail under Patch 2. Each expected value was observed in that run. The tests use public project configuration, iteration, CLI invocation, and a generated lockfile, without replacing project implementation or inspecting source.
