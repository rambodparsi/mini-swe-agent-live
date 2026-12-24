# Behavioral analysis

Both public entry points reach the modified module-level `reorderGlyphs` function:
`TTFont.reorderGlyphs(order)` delegates to `reorderGlyphs(font, order)`.
Consequently, every change below is reachable through either entry point.
The patches retain the same length/set validation and table-loading checks.

## Differences and revealing inputs

1. **Position of `.notdef`.** Patch 1 installs the requested order verbatim.
   Patch 2 moves `.notdef` to the beginning, preserving the relative order of
   the other glyphs and not modifying the caller's list. A font with order
   `[.notdef, a, b]` and requested order `[b, .notdef, a]` reveals this even
   without CFF or layout tables. Test the module-level entry point and observe
   `getGlyphOrder()`; also check the supplied list remains unchanged.

2. **CFF charset.** Patch 1 assigns `new_glyph_order[1:]` to the CFF top
   dictionary charset, whereas Patch 2 assigns the complete order. A non-CID
   CFF font with `.notdef` already first isolates this from difference 1:
   requesting `[.notdef, b, a]` gives charset `[b, a]` in Patch 1 and
   `[.notdef, b, a]` in Patch 2. Test the TTFont method using a real CFF table
   constructed with FontBuilder, and inspect its public charset.

3. **CID CFF FDSelect.** Patch 1 leaves FDSelect unchanged. Patch 2 copies
   a nonempty FDSelect and constructs its gidArray in the requested glyph
   order using the original CharStrings selectors. A CID CFF font with
   distinct FD selectors for two swapped glyphs reveals this through its
   public FDSelect.gidArray. The original CharStrings INDEX keeps its original
   selector association under Patch 2. This needs a separate CID fixture;
   the two selected tests already distinguish both requested entry points
   without conflating this behavior with the charset difference.

Patch 1 updates CFF before layout traversal; Patch 2 updates it afterwards.
For ordinary successfully processed layout tables, both traverse using the
installed glyph order. On a layout traversal error they could leave different
partially updated CFF state, but this is not needed for the selected tests.
Fonts without `.notdef`, CFF, or differing selectors do not expose the
corresponding differences. Dictionary construction itself preserves the same
CharStrings values in both patches when the requested order already starts
with `.notdef`.

## Observed validation

`difftest /work/test_diff.py` reported both selected tests passing under
Patch 2 and failing with AssertionError under Patch 1 (and the base).
There were no validity warnings. This confirms the asserted Patch 2 outputs,
including preservation of the caller's requested list.
