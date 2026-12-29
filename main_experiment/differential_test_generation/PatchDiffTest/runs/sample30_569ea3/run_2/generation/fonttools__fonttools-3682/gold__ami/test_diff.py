import pytest

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib.reorderGlyphs import reorderGlyphs


@pytest.mark.parametrize("entrypoint", ["function", "method"])
def test_reorderGlyphs_cff_charset(entrypoint):
    """Check whether CFF reordering retains the first glyph in the charset."""
    original_order = [".notdef", "A", "B"]
    builder = FontBuilder(1000, isTTF=False)
    builder.setupGlyphOrder(original_order)
    charstrings = {}
    for name in original_order:
        pen = T2CharStringPen(500, None)
        charstrings[name] = pen.getCharString()
    builder.setupCFF(
        "DiffTest-Regular",
        {"FullName": "DiffTest Regular", "FamilyName": "DiffTest", "Weight": "Regular"},
        charstrings,
        {},
    )
    font = builder.font
    new_order = [".notdef", "B", "A"]

    if entrypoint == "function":
        reorderGlyphs(font, new_order)
    else:
        font.reorderGlyphs(new_order)

    assert font["CFF "].cff.topDictIndex[0].charset == [".notdef", "B", "A"]
