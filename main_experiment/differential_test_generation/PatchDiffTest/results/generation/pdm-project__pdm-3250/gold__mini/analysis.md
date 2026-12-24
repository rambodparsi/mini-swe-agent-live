# Behavioral comparison and test plan

## Direct changes

Patch 1 only changes group selection. It constructs a normalized-name-to-project-key mapping, translates requested and excluded names through it, and returns the keys supplied by `Project.iter_groups`. Patch 2 instead normalizes requested and optional group names and returns those normalized strings. A mixed-case optional key such as `Web_Tools`, selected as `web-tools`, should therefore return `Web_Tools` in Patch 1 but `web-tools` in Patch 2. This does not depend on ambiguous duplicate normalized names.

Patch 2 additionally changes `Project.iter_groups` to enumerate raw dependency-group and legacy dev-dependency keys instead of the combined `dev_dependencies` view. Non-normalized development keys (for example `Dev_Tools`) expose whether that view normalizes names. The raw spelling is preserved by Patch 2. The same enumeration feeds `all_dependencies`, locking, and direct-minimal-version resolution; these paths may fail when a raw key cannot be retrieved using the existing dependency lookup logic.

Patch 2 changes `use_pyproject_dependencies` to examine raw development definitions and to reject a group whose normalized spelling matches an existing differently spelled optional or development group. Patch 1 has no such collision check. Calling it with `web-tools` when optional group `Web_Tools` exists should return an empty editable array in Patch 1 and raise `PdmUsageError` in Patch 2. Calling it with an exact mixed-case development key may instead return that group's existing dependencies only in Patch 2. Raw development include-group definitions may also differ from the previously flattened view.

Patch 2 changes the editable-add guard to normalize the destination before checking the normalized development-dependency view. An editable addition to an existing mixed-case development group without the dev flag can therefore get past the guard only in Patch 2. The CLI also reaches dependency editing and selection, so simpler optional-group collision inputs can distinguish the public caller without requiring external package downloads.

## Targets and revealing inputs

1. `Project.iter_groups`: a development group named `Dev_Tools`; compare the returned spelling.
2. `Project.use_pyproject_dependencies`: existing optional `Web_Tools`, requested `web-tools`; compare collision rejection with empty-array creation.
3. `GroupSelection.__iter__`: optional `Web_Tools`, select `web-tools` without default or dev groups; compare the returned key spelling.
4. `pdm.pytest.caller`: invoke `pdm add` for an alias of an existing non-normalized optional group, with resolution/installation disabled where supported; inspect result/exception. Alternatively exercise the changed editable guard using a local fixture project.
5. `actions.do_lock`: lock a project containing a non-normalized development key using the supplied local repository fixture; inspect outcome and lockfile group metadata. This reaches iter_groups directly and via all_dependencies.
6. `Project.add_dependencies`: add a requirement to `web-tools` with existing optional `Web_Tools`; Patch 2 rejects the collision while Patch 1 creates another group.
7. `RLResolver.resolve`: resolve a local-fixture requirement with direct-minimal-version selection enabled and a non-normalized development group present. The provider evaluates all_dependencies via iter_groups; compare success with failed group lookup.
8. `FixtureRequest.getfixturevalue`: dynamically request a fixture that edits the colliding optional group. The fixture uses only the public dependency editing API; compare propagation of the collision error.

All predictions will be checked with difftest before finalizing assertions. Tests will use public metadata/dependency_groups accessors, no project monkeypatching, and local repository/package fixtures only. If a higher-level target does not expose a distinct behavior with supported inputs, the report will explain that rather than fabricate an assertion.

## Confirmed results

The final difftest run confirms eight distinguishing tests, one for each requested entry point:

- `iter_groups`: Patch 1 yields `default` and `dev-tools`; Patch 2 yields `default` and `Dev_Tools`.
- `use_pyproject_dependencies`: Patch 2 raises `PdmUsageError` for the optional alias; Patch 1 returns without raising.
- `GroupSelection.__iter__`: Patch 1 returns `["Web_Tools"]`; Patch 2 returns `["web-tools"]`.
- CLI caller: with the local repository fixture, `add --group web-tools --no-sync --frozen-lockfile urllib3` exits successfully under Patch 1. Patch 2 exits with code 1 and reports the non-normalized collision.
- `do_lock`: Patch 1 successfully locks the mixed-case development group using its normalized view. Patch 2 raises `PdmUsageError: Non-exist group Dev_Tools` because enumeration and lookup disagree. The final test asserts that observed exception rather than the initially hypothesized lockfile spelling.
- `add_dependencies`: Patch 2 rejects the optional alias; Patch 1 does not raise.
- `RLResolver.resolve`: requesting direct-minimal-version resolution makes the provider examine the project's direct dependencies. Patch 1 resolves successfully using the local repository; Patch 2 raises the same raw development-group lookup error.
- `getfixturevalue`: dynamically obtaining a fixture which calls the public dependency-editing API propagates Patch 2's collision error; Patch 1 completes fixture setup.

All package-resolution paths use the supplied local repository fixture. Tests neither inspect project implementation nor replace project code. The final suite has no difftest validity warnings.
