# Behavioral differences and test plan

Both public entry points ultimately call the same `reorderGlyphs` implementation:
the standalone function directly, and `TTFont.reorderGlyphs` through delegation.
The existing length/set validation and OpenType coverage traversal are unchanged.

1. Patch 1 normalizes a requested permutation by moving `.notdef` to the front,
   while preserving the relative order of the other glyphs and leaving the
   caller's list unchanged. Patch 2 installs the requested order unchanged.
   A valid font and a permutation with `.notdef` last reveal this through
   `getGlyphOrder()` (and `getGlyphID('.notdef')`). This applies to either entry
   point, including fonts with no CFF table.
2. For CID-keyed CFF fonts with a nonempty FDSelect, Patch 1 copies and permutes
   the top dictionary's FDSelect using each glyph's original selector. It keeps
   the original selector associated with the original CharStrings INDEX.
   Patch 2 changes only the charset and CharStrings mapping, leaving FDSelect
   in the old glyph order. A permutation exchanging glyphs assigned to different
   font dictionaries, with `.notdef` left first, isolates this difference.
   The public FDSelect sequence should follow each glyph after reordering;
   serialization and reload can additionally expose the resulting assignments.
   Both public entry points have this behavior.
3. Patch 1 indexes the CharStrings mapping while Patch 2 uses `get`, so a missing
   mapping entry raises KeyError in Patch 1 but becomes None in Patch 2. No test
   is planned for this because a valid font should have a charstring for every
   glyph, and the other two differences admit normal valid inputs.

Tests will use only public APIs and valid font fixtures. No source inspection or
replacement of project code is needed. Tests will be parametrized over the two
public entry points, with one case per independent behavior for each target.

## Observed results

The CID fixture selected is
`Tests/varLib/data/master_sparse_cff2/MasterSet_Kanji-w0.00.ttx`.
Importing it and saving/reloading through TTFont produces a CFF font whose
FDSelect sequence is `[0, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1]`.
Swapping glyph positions 1 and 3 leaves `.notdef` fixed and yields
`[0, 1, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1]` under Patch 1, but not Patch 2.
The other test uses Test-Regular.ttf with the non-notdef glyphs reversed and
.notdef last in the request. Patch 1 returns the normalized order without
mutating the request; Patch 2 does not return that normalized order.

The first difftest run confirmed that both test behaviors pass under Patch 1
and fail under Patch 2 for each entry point. The fixture path was then simplified
to a repository-relative path to avoid the runner's __file__ inspection warning.
