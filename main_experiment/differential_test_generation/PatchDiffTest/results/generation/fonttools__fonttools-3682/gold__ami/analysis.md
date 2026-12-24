# Patch behavior and test plan

Both public entry points reach the same reorderGlyphs implementation: the
TTFont method delegates to the module function. Both patches validate the
requested glyph order and update the font's glyph order before the changed code.

## Differences

1. Patch 1 assigns the entire requested order to the public CFF Top DICT charset;
   Patch 2 assigns only entries after the first. A valid CFF font with order
   [.notdef, A, B], reordered to [.notdef, B, A], exposes this immediately in
   `font['CFF '].cff.topDictIndex[0].charset`. This applies to both entry points.
   The shortened charset may also affect the ability to compile/save the font:
   test that downstream behavior through the TTFont method and public save API.
2. Patch 1 uses mapping.get while Patch 2 uses mapping indexing. If a requested
   glyph lacks a charstring, Patch 1 inserts None whereas Patch 2 raises KeyError.
   A normal valid CFF font has charstrings for every glyph. Do not manufacture
   inconsistent font internals just to reach this difference.
3. Patch 1 performs the CFF changes after layout coverage reordering; Patch 2
   performs them before. A layout-reordering failure could therefore leave
   different partial CFF state. Do not mock layout code or invent malformed
   tables to force this ordering difference.

## Tests

Use FontBuilder and T2CharStringPen to build a real three-glyph CFF font,
without replacing project behavior. The module-function test observes the public
CFF charset after a permutation. The TTFont-method test exercises downstream
serialization after the same kind of valid permutation. These cover distinct
observable outcomes (in-memory table data and compilation), rather than duplicating
the charset assertion for both entry points. Confirm assertions using difftest.

## Observed results

`difftest /work/test_diff.py` reports both tests passing with Patch 1 and failing
with Patch 2, with no validity warnings. The charset equality fails under Patch 2.
Saving the reordered CFF font raises AssertionError under Patch 2; under Patch 1
it succeeds and produces an OpenType `OTTO` header. The base version fails the
charset test and passes the serialization test. Thus neither test merely detects
that some patch was applied: each specifically distinguishes the two patches.
