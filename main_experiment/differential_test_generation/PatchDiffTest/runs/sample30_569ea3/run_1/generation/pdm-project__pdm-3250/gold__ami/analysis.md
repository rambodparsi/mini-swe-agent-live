# Behavioral analysis before writing tests

Neither patch is assumed correct. The supplied diffs identify these differences:

* `Project.iter_groups`: Patch 1 enumerates raw keys from dependency-groups and legacy dev-dependencies, whereas Patch 2 retains the merged `dev_dependencies` accessor. Non-normalized development group names (e.g. `Build_Tools`) can therefore reveal raw versus canonical names; overlapping legacy/new groups may also differ.
* `Project.use_pyproject_dependencies`: Patch 1 uses raw development tables, accepts exact raw spellings, and raises PdmUsageError when only a normalized-equivalent spelling exists (also for optional groups). Patch 2 retains normalized development lookup and does not add collision checks. Query an existing optional group under a case/separator variant; separately query an exactly spelled raw development group.
* `GroupSelection.__iter__`: Patch 1 normalizes optional group names and the valid group universe; Patch 2 does not. Selecting `:all` for an optional group named `Feature_Set`, or selecting its canonical spelling, exposes this distinction. Exclusion by canonical spelling is another consequence of the same difference.
* CLI `caller` / `Command.do_add`: Patch 2 normalizes the single destination group in `GroupSelection.one`; Patch 1 preserves the supplied spelling. Adding a package to a previously absent mixed-case optional group should expose the persisted destination spelling. Patch 1 additionally normalizes the editable permission check, which can matter for existing development groups.
* `do_lock`: its default group enumeration uses iter_groups. A noncanonical development group can change recorded lock groups and/or the dependency lookup. Use an empty noncanonical group to isolate naming without requiring package downloads.
* `Project.add_dependencies`: delegates group lookup to use_pyproject_dependencies. Adding to a canonical-equivalent but differently spelled optional group reveals the new collision exception versus creation of another table entry.
* `RLResolver.resolve`: direct-minimal resolution consults all_dependencies and thus iter_groups. A noncanonical development group can affect whether its requirements are recognized as direct, or cause lookup failure. Runtime signatures and fixture behavior will be checked to find a public construction of this path.
* pytest `getfixturevalue`: has no independent patch, but a dynamically requested fixture can perform dependency insertion and expose the same collision handling through the documented fixture API.

Tests will use public project metadata/dependency-group accessors, public entry points, local fixtures, and stable fake repository data. No private state or project-code replacement will be used. Assertions will be retained only after observing the relevant behavior under difftest.

## Confirmed observations from difftest

Seven focused tests all pass under Patch 1 and fail under Patch 2:

1. Raw development enumeration returns `Build_Tools` under Patch 1 and `build-tools` under Patch 2.
2. Exact raw development lookup returns `['demo']` under Patch 1 and an empty array under Patch 2.
3. Optional `:all` iteration returns `feature-set` under Patch 1 and `Feature_Set` under Patch 2.
4. CLI addition with `--no-sync --no-lock -G Feature_Set requests` persists the optional-group key `Feature_Set` under Patch 1 and `feature-set` under Patch 2. The local repository fixture avoids network access.
5. Locking an empty `Build_Tools` development group raises `PdmUsageError: Non-exist group Build_Tools` under Patch 1; Patch 2 succeeds with canonical lock groups. Thus the initial hypothesis of merely recording different spellings was superseded by the observed lookup failure.
6. Dynamically requesting a fixture that inserts into `feature-set` when optional `Feature_Set` exists raises the collision PdmUsageError under Patch 1; Patch 2 performs the insertion without that exception. This single test covers getfixturevalue and add_dependencies without duplicating a collision test.
7. Calling RLResolver.resolve with direct_minimal_versions and a raw development group also raises the same missing-group error under Patch 1; Patch 2 resolves successfully. This confirms that direct-requirement discovery traverses the changed enumeration and fails on the raw spelling.

The final tests assert only these observed values/exceptions. Public APIs and ordinary pytest/project/repository fixtures suffice; no project implementations are replaced and no private attributes are inspected.
