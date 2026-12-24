# Patch comparison and test plan

## Behavioral differences

* `Project.iter_groups`: Patch 1 enumerates original dependency-group and legacy
  dev-dependency table keys; Patch 2 uses the merged, normalized
  `dev_dependencies` view. A dependency group named `Build_Tools` should therefore
  expose different group names. Optional dependency keys remain raw in both.
* `Project.use_pyproject_dependencies`: Patch 1 searches the raw development
  tables and rejects an alias whose normalized spelling is already present.
  Patch 2 searches the normalized merged development view and does not reject
  aliases in optional tables. Exact raw development names, normalized aliases,
  and optional/development name collisions distinguish these paths.
  Patch 1 also updates the raw dependency-groups mapping when combining legacy
  settings, so projects using both formats can have additional mutation effects.
* `GroupSelection.__iter__`: both patches normalize requested/excluded names,
  but only Patch 1 normalizes optional names and the valid-group set. Selecting
  a mixed-case optional group explicitly should succeed only in Patch 1;
  selecting `:all` exposes normalized versus original optional names.
* The CLI `caller` reaches `Command.do_add`. Patch 2 additionally normalizes
  `GroupSelection.one()`, while Patch 1 preserves the requested group name.
  Adding a package to a newly named mixed-case development group should persist
  different table keys. Patch 1 also normalizes the dev-membership check before
  rejecting editable additions.

## Target coverage plan

1. `iter_groups`: enumerate a non-normalized development group.
2. `use_pyproject_dependencies`: read an exact raw development name, or reject
   a spelling collision in optional dependencies.
3. `GroupSelection.__iter__`: select a non-normalized optional group.
4. `caller`: add to a new mixed-case group using the CLI without network work.
5. `do_lock`: lock an empty mixed-case development group and inspect lock groups.
6. `add_dependencies`: exercise collision detection through a real update.
7. `RLResolver.resolve`: direct-minimal resolution consults all project groups;
   mixed-case development groups may change whether a requirement is direct.
   Use the existing fake repository and public resolver factory.
8. `getfixturevalue`: dynamically request a fixture that updates an existing raw
   development group, observing preservation of its existing dependencies.

All cases use public project/selection/CLI/resolver/pytest interfaces. No project
code is replaced, and test outcomes will be finalized only after difftest runs.

## Observations from the diagnostic difftest run

* Raw development-group enumeration: Patch 1 returns `Build_Tools`; Patch 2
  returns `build-tools` (both also include `default`).
* Exact raw development lookup returns `['requests']` in Patch 1 and `[]` in
  Patch 2.
* Explicit `Web_UI` optional selection yields `['web-ui']` in Patch 1 and `[]`
  in Patch 2.
* Adding `requests` with CLI `-dG Build_Tools --no-sync --save-wildcard` succeeds
  in Patch 2 and creates `build-tools`. Patch 1 fails during the command's lock
  processing after announcing the raw group name.
* Locking an empty raw development group succeeds in Patch 2, recording
  `['default', 'build-tools']`; Patch 1 raises `PdmUsageError` with
  `Non-exist group Build_Tools`. The raw enumeration is incompatible with
  downstream dependency retrieval.
* Adding to `web-ui` when optional `Web_UI` exists raises the new collision
  error in Patch 1. Patch 2 instead creates a second optional table entry.
* Direct-minimal resolution with `django` in raw development group `Build_Tools`
  raises the same non-existent-group error in Patch 1. Patch 2 resolves django
  1.11.8 and pytz 2019.6 using the fixture repository.
* A dynamically requested fixture that appends `pytz` to `Build_Tools` preserves
  `requests` in Patch 1; Patch 2 overwrites the list with only `pytz`.

The final tests choose Patch 1's observed values for enumeration, direct raw
lookup, optional selection, collision rejection, and fixture-driven updates;
Patch 2's observed values for CLI add, locking, and resolution. Each test checks
one observable outcome of its target interface. All expected values/exceptions
were observed in the diagnostic difftest run before adding assertions.
