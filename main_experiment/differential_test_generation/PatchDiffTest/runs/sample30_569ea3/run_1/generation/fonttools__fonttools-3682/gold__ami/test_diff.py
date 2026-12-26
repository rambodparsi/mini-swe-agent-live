import pytest

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib.reorderGlyphs import reorderGlyphs


@pytest.mark.parametrize('entry_point', ['function', 'method'])
def test_reorderGlyphs_cff_charset(entry_point):
    """Check whether CFF reordering retains the leading .notdef charset entry."""
    builder = FontBuilder(1000, isTTF=False)
    builder.setupGlyphOrder(['.notdef', 'a', 'b'])
    charstrings = {}
    for name in ['.notdef', 'a', 'b']:
        pen = T2CharStringPen(500, None)
        charstrings[name] = pen.getCharString()
    builder.setupCFF(
        'DiffTest-Regular',
        {'FullName': 'DiffTest Regular', 'FamilyName': 'DiffTest', 'Weight': 'Regular'},
        charstrings,
        {},
    )
    font = builder.font
    new_order = ['.notdef', 'b', 'a']

    if entry_point == 'function':
        reorderGlyphs(font, new_order)
    else:
        font.reorderGlyphs(new_order)

    assert font['CFF '].cff.topDictIndex[0].charset == ['.notdef', 'b', 'a']
