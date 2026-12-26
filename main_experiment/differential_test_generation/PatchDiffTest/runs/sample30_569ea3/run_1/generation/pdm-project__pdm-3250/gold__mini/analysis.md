# Patch comparison

Patch 1 changes only GroupSelection translation: normalize a requested/excluded
name to find its stored project key, then return that stored spelling. Patch 2
normalizes requested/excluded/optional names and returns normalized spellings.
For an optional group `QA_Test`, iterating a selection for `qa-test` (or :all)
therefore returns `QA_Test` in Patch 1 and `qa-test` in Patch 2.

Patch 2 additionally enumerates raw development-group keys instead of the
normalized merged `dev_dependencies` keys. A modern `QA_Test` and legacy
`Build.Tools` group reveal this directly in Project.iter_groups. do_lock calls
iter_groups and then get_dependencies; the latter still accepts normalized dev
keys, so automatic locking of a raw mixed-case group succeeds in Patch 1 but
raises a missing-group error in Patch 2. RLResolver.resolve with direct-minimal
versions similarly reaches all_dependencies -> iter_groups through direct
requirement classification, exposing the same inconsistent keys.

Patch 2's use_pyproject_dependencies looks up raw dev tables and rejects a
normalization-equivalent, non-exact name (also in optional groups). Patch 1
uses normalized merged dev keys and does not reject optional aliases. Inputs:
* exact raw modern key `QA_Test` containing pytest: empty array in Patch 1,
  existing dependencies in Patch 2;
* optional key `QA_Test`, request `qa-test`: empty array in Patch 1 versus
  PdmUsageError in Patch 2;
* same exact normalized key in modern and legacy tables: concatenated arrays
  in Patch 1, legacy array replacing modern array in Patch 2.
Project.add_dependencies reaches this lookup directly, so adding to an optional
alias succeeds in Patch 1 and raises in Patch 2. Dynamically requesting a
fixture that calls this public lookup exposes the same difference through
pytest getfixturevalue.

The public pdm caller reaches add.Command.do_add, which calls this lookup.
`add -G qa-test --no-sync pytz` with existing optional `QA_Test` is accepted by
Patch 1 and rejected by Patch 2, when adding a package. An empty add instead fails under both patches, with different diagnostics, so the final CLI test supplies pytz. Patch 2 also normalizes
the dev-membership check for editables in do_add: for an existing mixed-case
dev spelling, its early acceptance differs, although subsequent raw-group
lookup/enumeration can still reject the operation. The CLI test will use the
optional collision to avoid unrelated editable installation failures.

Tests use public pyproject metadata, dependency_groups, settings, selection,
project methods and the pdm fixture, with the existing local repository fixture
for offline locking/resolution. No project code is replaced or inspected by
the tests. Probe runs precede final assertions.

## Observed validation results

Assertion-free probes and diagnostic runs confirmed all return values used by
the final assertions. Patch 1 enumerates build-tools/default/qa-test; Patch 2
enumerates Build.Tools/QA_Test/default. Exact raw lookup returns [] versus
[pytest]; merged lookup returns [pytest, pytz] versus [pytz]. Optional alias
lookup returns [] versus raising PdmUsageError. Selection yields [QA_Test]
versus [qa-test]. Adding pytz via the CLI exits 0 versus 1. Project-level add
returns [pytz] versus raising. Locking stores [default, qa-test] versus raising
Non-exist group QA_Test. Direct-minimal resolution returns certifi, chardet,
idna, requests, urllib3 versus the same missing-group error. Dynamic fixture
lookup returns [] versus the alias error. All final tests choose the observed
Patch 1 outcome, without depending on unordered iteration or external network.
