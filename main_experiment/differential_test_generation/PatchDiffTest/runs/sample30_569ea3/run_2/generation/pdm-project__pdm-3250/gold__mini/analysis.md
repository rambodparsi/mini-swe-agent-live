# Semantic differences and test plan

Patch 1 changes group selection only. It looks up normalized spellings, but
returns the keys from `Project.iter_groups()`. The unchanged `iter_groups()`
uses the normalized, merged `pyproject.dev_dependencies` view; optional group
keys retain their spelling.

Patch 2 changes selection to return normalized optional group names. Its
`iter_groups()` instead enumerates raw keys in dependency-groups and legacy
PDM dev-dependencies. Its dependency-array accessor uses a raw, shallow merge
of those two tables (legacy entries overwrite matching dependency-group
entries), and rejects aliases which normalize to an existing key. These are
observable differences, not an assumption that either representation is right.

## Targets and revealing inputs

1. **Project.iter_groups**: mixed-case/underscore keys in both development
   tables. Patch 1 exposes their normalized names; Patch 2 exposes raw keys.
2. **Project.use_pyproject_dependencies**: an exact raw development-group key
   is found only by Patch 2. Separately, a group split between the two dev
   tables is combined by Patch 1 but overwritten by Patch 2.
3. **GroupSelection.__iter__**: select a mixed-spelling optional group by a
   normalized alias. Patch 1 emits the original optional key; Patch 2 emits
   the normalized spelling. No private cached property needs to be called.
4. **pdm.pytest caller / add command**: supply an editable local project to a
   mixed-spelling alias of a normalized development group without `-d`.
   Patch 1 rejects it as an optional editable. Patch 2's changed editable
   check accepts the alias, then the dependency accessor rejects its spelling.
   Observe the CLI's diagnostic without performing an install.
5. **actions.do_lock**: use a mixed-spelling development group, without an
   explicit groups argument. Patch 1 enumerates and reads the normalized key;
   Patch 2 enumerates a raw key that `get_dependencies` cannot find. This can
   be exercised with an empty group and no network requirements.
6. **Project.add_dependencies**: add to an optional-group alias differing only
   in normalization. Patch 1 creates a second key; Patch 2 raises the explicit
   non-normalized-form usage error before changing dependencies.
7. **RLResolver.resolve**: enable direct-minimal-versions and include a
   non-normalized development group. Provider direct-requirement detection
   reads `all_dependencies`, which enumerates `iter_groups`; Patch 2 fails
   reading the raw dev key, whereas Patch 1 resolves against the local fake
   repository. Construct the resolver using the public resolver API.
8. **FixtureRequest.getfixturevalue**: dynamically request a local fixture
   which retrieves a normalized alias of a raw development-group key via
   `use_pyproject_dependencies`. Patch 1 finds the normalized merged entry;
   Patch 2 raises the alias-collision error. The fixture mechanism itself is
   unchanged; its visible setup result differs through this call chain.

Tests will use public configuration tables, public methods, repository test
fixtures, and local project paths only. They will not inspect code, replace
project implementations, or depend on unordered iteration. Candidate outcomes
will first be observed with difftest, then encoded as assertions.

## Observed validation

The observation run confirmed every planned difference. The final
`difftest /work/test_diff.py` run reported 9/9 distinguishing tests and no
validity warnings. Four tests pass on Patch 2 (raw-key enumeration, exact
raw-key dependency access, CLI alias diagnostic, optional alias rejection).
Five pass on Patch 1 (combined dev dependencies, retained optional spelling,
locking, direct-minimal resolution, and dynamic fixture alias access).
All asserted values and diagnostics were observed in the initial probe run.
