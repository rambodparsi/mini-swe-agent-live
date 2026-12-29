# Behavioral differences and test inputs

`TTFont.reorderGlyphs` delegates to the module-level `reorderGlyphs`, so both
public entry points expose the same changes.

* Patch 1 preserves a supplied permutation literally. Patch 2 moves `.notdef`
  to glyph ID zero when present, preserving the relative order of the other
  names and leaving the caller's list untouched. A TrueType font with an input
  permutation that moves `.notdef` to the end isolates this difference from CFF
  handling. Observe the result with `getGlyphOrder()`.
* For CFF fonts, Patch 1 assigns the requested order without its first element
  to the top dictionary's public `charset`. Patch 2 includes the full glyph
  order. Using the unchanged glyph order of the existing two-glyph
  `IBMPlexSans-Bold.subset.otf` fixture keeps `.notdef` first and isolates the
  charset difference (it occurs even for an identity permutation). Observe the CFF table's
  public charset after reordering.
* For CID-keyed CFF with a nonempty FDSelect, Patch 2 copies and reorders the
  top dictionary's FDSelect selectors, while Patch 1 leaves that selection
  array unchanged. Moving glyphs with different font-dictionary selectors
  would reveal this through the top dictionary's public FDSelect.gidArray.
  This requires a separate CID fixture and is not needed for the two independent
  behavioral classes selected for each entry point.
* Patch 1 updates CFF before layout traversal; Patch 2 does so afterwards.
  The supplied changes alone do not establish another observable difference
  for valid layout data, so no test relies on error timing or malformed tables.

The planned tests use repository font fixtures and public table attributes;
there are no mocks or accesses to private implementation state. Assertions
will be based on observations from executing both patched versions.
