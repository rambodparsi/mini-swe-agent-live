from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.reorderGlyphs import reorderGlyphs


def test_reorderGlyphs_keeps_notdef_at_gid_zero():
    """Only Patch 2 normalizes a requested noninitial .notdef to glyph ID zero."""
    font = TTFont()
    font.setGlyphOrder([".notdef", "a", "b"])
    requested = ["b", ".notdef", "a"]

    reorderGlyphs(font, requested)

    assert font.getGlyphOrder() == [".notdef", "b", "a"]
    assert requested == ["b", ".notdef", "a"]


def test_ttfont_reorderGlyphs_preserves_complete_cff_charset():
    """Only Patch 2 includes the first glyph in the reordered CFF charset."""
    builder = FontBuilder(1000, isTTF=False)
    builder.setupGlyphOrder([".notdef", "a", "b"])
    charstrings = {}
    for name in [".notdef", "a", "b"]:
        pen = T2CharStringPen(500, None)
        charstrings[name] = pen.getCharString()
    builder.setupCFF("DiffTest-Regular", {}, charstrings, {})
    font = builder.font

    font.reorderGlyphs([".notdef", "b", "a"])

    assert font["CFF "].cff.topDictIndex[0].charset == [".notdef", "b", "a"]
