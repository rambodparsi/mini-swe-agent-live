# Behavioral comparison

Patch 1 builds a normalized-name-to-project-key mapping, then translates both requested and excluded groups back to existing keys. Patch 2 instead normalizes requests/exclusions without restoring the stored spelling. With canonical project keys these normally agree; with mixed case, underscores, or dots in stored keys they need not.

## GroupSelection.__iter__

Iteration evaluates the translated group selection. Distinct revealing input classes are:

1. Explicit optional-group selection: store `Docs_Tools`, request `docs-tools`, disable default and development groups. Patch 1 should retain `Docs_Tools`; Patch 2 should discard `docs-tools` as nonexistent.
2. Exclusion following `:all`: store `Docs_Tools`, request all optional groups, exclude `docs-tools`. Patch 1 should remove the original key; Patch 2 should leave it selected.
3. Production guard: store a development group `Build_Tools`, explicitly request `build-tools` with dev=False. Patch 1 should recognize the development group and raise PdmUsageError; Patch 2 may miss the guard and discard the unrecognized normalized name. This depends on whether the project preserves development keys and will be verified experimentally.

## pdm.pytest caller (the pdm fixture)

The caller dispatches real CLI commands. CLI group selection reaches the same translation through iteration/membership, so a lock command selecting an existing noncanonical optional group can expose differing lockfile group metadata without installing packages. In addition, `add -G Docs_Tools` reaches `GroupSelection.one()`: Patch 1 preserves the supplied spelling, whereas Patch 2 changes it to `docs-tools`. Inspecting the public pyproject optional-dependencies mapping after adding a fixture package should expose this independent difference.

Tests will use real project fixtures and public APIs only. No project functions will be replaced, and test execution will not inspect source or private state. Expected outcomes above are hypotheses until confirmed by difftest; final assertions will use observed results.

# Observed results and final scope

`difftest` confirmed these outcomes:

| Case | Patch 1 | Patch 2 |
| --- | --- | --- |
| Explicit `docs-tools` selecting stored optional key `Docs_Tools` | `['Docs_Tools']` | `[]` |
| `:all` excluding `docs-tools` with stored key `Docs_Tools` | `[]` | `['Docs_Tools']` |
| CLI `add --no-sync --group Docs_Tools requests` | optional key `Docs_Tools` | optional key `docs-tools` |

Both CLI commands succeeded using the repository's offline `repository` fixture. The CLI test reaches group handling through the real caller and add command: `one()` determines the key subsequently written into optional dependencies, and locking processes the resulting selection. Its assertion checks public metadata, not implementation details.

The attempted production/development guard case raised the same error under both patches; it is not included in the final tests. The lock-command alternative was unnecessary because the add test provides independent caller coverage and exposes the additional `one()` change. Canonical-key cases and normalized-name collisions are not needed to distinguish these patches; avoiding collisions also avoids any set-order dependence.

Final assertions use the observed Patch 1 values. All three final tests pass under Patch 1 and fail under Patch 2.
