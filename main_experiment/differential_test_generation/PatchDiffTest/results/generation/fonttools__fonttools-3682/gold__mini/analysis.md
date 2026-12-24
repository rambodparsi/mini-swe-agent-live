# Patch comparison and test plan

Both entry points reach the same implementation: `TTFont.reorderGlyphs`
delegates to the standalone `reorderGlyphs`. Both patches validate the order,
load the font, set its glyph order, reorder OpenType coverage data, and update
CFF charset/CharStrings ordering.

## Semantic differences

1. Patch 1 normalizes an order containing `.notdef` to put that glyph first,
   preserving the relative order of the others and not modifying the input
   list. Patch 2 uses the requested order unchanged. A public TTFont containing
   `.notdef`, `A`, `B`, reordered to `B`, `.notdef`, `A` exposes this without
   depending on CFF or layout tables. The standalone-function test checks the
   resulting public glyph order and that the caller's list remains unchanged.
2. For a nonempty CFF FDSelect, Patch 1 copies it and builds selectors in the
   new glyph order using each CharString's original selector. It preserves the
   original selection data attached to the indexed CharStrings. Patch 2 leaves
   FDSelect in the original order. The TTFont-method test uses a real CID font
   imported from repository XML, with one non-missing glyph assigned to FD 0
   in the input XML. A compile/reload makes the input an indexed CFF font.
   Swapping two non-missing glyphs with different font dictionaries exposes
   this difference through the public CFF FDSelect.gidArray. `.notdef` remains
   first so this test is independent of difference 1.
3. Patch 1 indexes the CharStrings mapping, while Patch 2 uses `get`. A missing
   mapping entry could therefore raise KeyError versus inserting None. Such
   an input would require an inconsistent CFF font; no test will depend on it.

For a valid non-CID CFF font whose requested order already starts with
`.notdef`, both patches perform the same CFF mapping and charset reorder.
Removing unused typing imports has no relevant public behavioral effect.

Each selected test isolates one difference and exercises a different target.
Neither patch is assumed correct; difftest will establish the exact outcomes.

## Observed verification

`difftest /work/test_diff.py` confirms both tests pass with Patch 1 and fail
with Patch 2 (and with the base revision). The final run reports no validity
warnings. In particular, Patch 1 produced the asserted normalized glyph order
and selector array; the input-order nonmutation assertion also passed.
