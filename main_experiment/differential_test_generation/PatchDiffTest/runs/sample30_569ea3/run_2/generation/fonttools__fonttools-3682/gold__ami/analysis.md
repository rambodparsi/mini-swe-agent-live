# Patch behavior and test plan

## Call relationship

The module-level `fontTools.ttLib.reorderGlyphs.reorderGlyphs(font, order)`
is directly modified by both patches. `TTFont.reorderGlyphs(order)` delegates
to that function, so the CFF differences are reachable through both public
entry points. The removed typing imports in Patch 1 do not affect these calls.

## Differences

1. **CFF charset content.** Patch 1 assigns the entire requested glyph order
   to the first CFF top dictionary's public `charset`. Patch 2 assigns only
   `new_glyph_order[1:]`. A valid CFF font with original order
   `[".notdef", "A", "B"]`, reordered to `[".notdef", "B", "A"]`,
   exposes this directly: Patch 1 retains `.notdef` in the charset, and
   Patch 2 excludes it. The test will exercise this one difference through
   both entry points using parameterization, rather than duplicate it in
   separately written tests. The expected charset is to be verified with
   difftest before submission.

2. **Missing CharStrings entries.** Patch 1 uses dictionary `get`, whereas
   Patch 2 uses subscription. A requested glyph absent from the CFF
   CharStrings would become a `None` entry in Patch 1 and raise `KeyError`
   in Patch 2. This requires inconsistent glyph-order/CharStrings data;
   the tests will not manufacture a malformed font to expose it.

3. **Ordering relative to layout updates.** Patch 1 updates CFF after the
   layout traversal; Patch 2 does so before it. If layout processing raises,
   partial CFF state can therefore differ. The proposed ordinary valid font
   has no failing layout tables, so this is not a separate test case. No
   project functions or attributes will be replaced to create a failure.

Fonts without a CFF table do not encounter either added block. The tests use
FontBuilder and T2CharStringPen to construct valid CFF input, call the public
entry points, and read the public CFF charset without inspecting source or
private state.

## Observed verification

`difftest /work/test_diff.py` confirmed that both parameterized cases pass
under Patch 1 and fail with an AssertionError under Patch 2. Both also fail
on the base version. The asserted complete reordered charset was therefore
observed under Patch 1, not merely inferred. No validity warnings were
reported. Each target is covered by one case of the shared test.
