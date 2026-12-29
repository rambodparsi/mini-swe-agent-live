# Semantic comparison

Both entry points execute the same implementation: TTFont.reorderGlyphs delegates
to fontTools.ttLib.reorderGlyphs.reorderGlyphs. The existing length/set validation,
loading, and OpenType coverage traversal are shared.

## Differences and revealing inputs

1. Patch 1 normalizes a valid permutation containing `.notdef` so that this glyph
   remains at glyph ID zero. Patch 2 installs the permutation literally. A loaded
   TrueType fixture with `.notdef` moved to the end reveals the difference through
   getGlyphOrder(). Patch 1 makes a new list rather than mutating the input.
   The standalone-function test will cover this difference.

2. For CFF1 CID fonts with a populated FDSelect, Patch 1 copies the selector object
   and builds its glyph-ID array in the new order using the existing charstrings'
   selectors. Patch 2 leaves the old array unchanged. Load the multi-FD Kanji
   master fixture through XML, save and reload it to populate the indexed CFF
   representation, then reverse all glyphs except `.notdef`. The font has distinct
   selectors among non-default glyphs, so this isolates selector handling from
   the `.notdef` change. Compare the resulting top dictionary's public FDSelect
   array with selectors obtained by glyph name before reordering. The TTFont
   method test will cover this difference.

3. Patch 1 uses dictionary indexing for CFF charstring names, whereas Patch 2
   uses get(). A missing charstring could produce KeyError versus None, but this
   requires an inconsistent font whose declared glyph order includes a missing
   charstring. No test will rely on such an invalid input.

The import removals in Patch 2 do not change either target's normal behavior.
For non-CID CFF fonts with `.notdef` already first, both patches reorder the
charset and charstring mapping in the same way. Empty FDSelect likewise does
not expose the selector difference.

## Observed verification

`difftest /work/test_diff.py` confirms both tests pass under Patch 1 and fail
with AssertionError under Patch 2 (and the base revision). The standalone
function restores the original order in the rotated `.notdef` case under Patch
1, without changing the caller's list. The method produces the expected
name-associated selector sequence under Patch 1, but retains the old positional
selector sequence under Patch 2. The final run has no validity warnings.
