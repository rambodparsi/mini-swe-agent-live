# Behavioral differences and test plan

Both entry points reach the same implementation: `TTFont.reorderGlyphs` delegates to the module-level `reorderGlyphs`. The supplied patches show three distinct differences:

1. For a valid permutation that moves `.notdef` away from index zero, Patch 1 uses that permutation unchanged; Patch 2 moves `.notdef` back to index zero without modifying the caller's list. A small in-memory TTFont with a glyph order and no CFF table isolates this difference. Observe `getGlyphOrder()` after each entry point.
2. With a CFF table and a permutation already keeping `.notdef` first, Patch 1 sets the CFF charset to the requested order minus its first entry, whereas Patch 2 retains the entire requested order. Build an ordinary CFF font using public construction APIs, then observe its public top dictionary charset. This avoids conflating charset handling with `.notdef` normalization.
3. With a nonempty CID CFF FDSelect, Patch 1 leaves the glyph-ID-to-font-dictionary mapping in its original order; Patch 2 copies and permutes that mapping to match the requested glyph order while keeping the CharStrings index's original selector attached. A CID CFF font whose reordered glyphs have different selectors exposes this via the public FDSelect mapping. This test will be included if a valid compact public fixture is available.

Tests will use real font objects, no mocks or replacements, and will assert only behavior confirmed by execution with difftest. There is no need to test validation failures, since neither patch changes their behavior. Each distinct behavior will be exercised separately through both entry points.

## Execution results

Four tests were implemented: two independent input classes for each public entry point. `difftest` confirmed all four pass with Patch 2 and fail with Patch 1. The `.notdef` tests observe the normalized order and unchanged input list; the CFF tests observe the complete charset for an order that already keeps `.notdef` first. They use the repository's real TestOTF-Regular XML fixture, compiled and reloaded via public APIs before reordering.

The optional FDSelect test was not included: the small CID fixtures examined have identical selectors for all non-`.notdef` glyphs, so reversing those glyphs would not independently reveal a selector permutation difference. A CID font with distinct selectors among non-`.notdef` glyphs would reveal it; for example, swapping two such glyphs would swap their top-dictionary FDSelect entries only with Patch 2. The two included behaviors already distinguish both requested functions without depending on synthetic CID internals.
