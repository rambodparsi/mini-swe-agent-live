# Behavioral comparison

Patch 1 maps normalized requested and excluded group names back to the original
keys exposed by `project.iter_groups()`. Patch 2 normalizes the input names but
does not translate them back. For a project with an optional group named
`QA_Tools`, requesting `qa-tools` should therefore retain `QA_Tools` in Patch 1
but discard the request as nonexistent in Patch 2. Iterating GroupSelection is
the public observation point.

Exclusions show a separate difference: selecting all optional groups inserts
original project keys under both patches. Excluding `qa-tools` should remove
`QA_Tools` in Patch 1, but not Patch 2. A canonical second group makes the
remaining selection observable independently of an empty selection.

For development groups, translating a spelling variant back to a project key
also affects the production-only guard: selecting `qa-tools` when `QA_Tools`
is a development group should trigger the production/dev conflict in Patch 1,
whereas Patch 2 can ignore the unmatched name instead.

The `pdm` pytest fixture exposes `caller`, which invokes the CLI. Running a
lock command on a project with empty optional groups reaches group translation
without requiring package downloads. Its resulting lock metadata should expose
the same original-key versus missing-group difference. This will be checked
experimentally before final assertions are retained.

Patch 2 also normalizes `GroupSelection.one()`, unlike Patch 1. CLI commands
that create or modify groups may expose that difference, but the initial tests
focus on the requested group-translation path and do not need to test `one()`.

## Observed results

`difftest /work/test_diff.py` confirms all three retained tests pass under
Patch 1 and fail under Patch 2 (and the base revision):

* Iterating an explicit `qa-tools` request yields `["QA_Tools"]` under Patch 1
  and `[]` under Patch 2.
* Iterating `:all` with `qa-tools` excluded yields `["docs"]` under Patch 1
  and retains both `QA_Tools` and `docs` under Patch 2. The test never relies
  on the ordering of a multi-element result.
* Calling the CLI lock command succeeds under both patches. The generated
  `pdm.lock` metadata records groups `["QA_Tools"]` under Patch 1 and `[]`
  under Patch 2. This checks persisted CLI output rather than internal state.

The initial CLI assertion attempted to use a nonexistent public `data`
attribute on Lockfile. It was replaced with parsing the generated TOML file;
the final run has no errors or validity warnings. The development-group guard
and `one()` differences described above are not needed for this minimal suite.
