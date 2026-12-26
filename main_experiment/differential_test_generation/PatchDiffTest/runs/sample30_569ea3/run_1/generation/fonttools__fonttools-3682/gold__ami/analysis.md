# Behavioral differences and test plan

Both entry points reach the same implementation: `TTFont.reorderGlyphs` delegates to the module-level `reorderGlyphs` function.

* **CFF charset contents:** Patch 1 assigns the entire requested glyph order to the first CFF top dictionary's public `charset`. Patch 2 assigns all but the first entry. A valid CFF font containing `.notdef`, `a`, and `b`, reordered to `.notdef`, `b`, `a`, exposes this difference. The test will exercise both entry points using the same parameterized case, rather than duplicate the behavioral check.
* **Missing charstring keys:** Patch 1 uses dictionary `get`, whereas Patch 2 uses indexing. An absent key would produce `None` versus `KeyError`. This requires a glyph order inconsistent with the CFF charstrings, so it is not used as a test input.
* **Operation ordering:** Patch 1 updates CFF after layout coverage processing; Patch 2 does so beforehand. A coverage-processing exception could leave different intermediate CFF states. No malformed layout tables or injected exceptions will be used to test this.
* Fonts without a `CFF ` table do not execute the changed block. The removed imports do not affect the behavior under test.

The test uses FontBuilder and T2CharStringPen to construct a real small CFF font, calls the selected public reorder interface, and checks the public CFF charset. No project implementation is replaced or inspected.

## Observed validation

`difftest /work/test_diff.py` reports that both parameterized cases pass with Patch 1 and fail with Patch 2. Both also fail on the unpatched base. The assertion checks that the public charset is exactly `['.notdef', 'b', 'a']`. No validity warnings were reported.
