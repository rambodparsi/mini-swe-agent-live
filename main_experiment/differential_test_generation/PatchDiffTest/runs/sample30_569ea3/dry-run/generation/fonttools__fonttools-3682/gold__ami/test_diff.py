from io import BytesIO

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib.reorderGlyphs import reorderGlyphs


def make_cff_font():
    builder = FontBuilder(1000, isTTF=False)
    order = ['.notdef', 'A', 'B']
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap({65: 'A', 66: 'B'})
    builder.setupHorizontalMetrics({name: (600, 0) for name in order})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({'familyName': 'ReorderTest', 'styleName': 'Regular',
                            'psName': 'ReorderTest-Regular'})
    builder.setupOS2(sTypoAscender=800, sTypoDescender=-200,
                     usWinAscent=800, usWinDescent=200)
    builder.setupPost()
    charstrings = {}
    for name in order:
        pen = T2CharStringPen(600, None)
        charstrings[name] = pen.getCharString()
    builder.setupCFF('ReorderTest-Regular', {}, charstrings, {})
    return builder.font


def test_reorderGlyphs_cff_charset():
    """The module function retains .notdef in the public CFF charset only in Patch 1."""
    font = make_cff_font()
    reorderGlyphs(font, ['.notdef', 'B', 'A'])
    assert font['CFF '].cff.topDictIndex[0].charset == ['.notdef', 'B', 'A']


def test_ttfont_reorderGlyphs_serialization():
    """The TTFont method produces a compilable CFF font only in Patch 1."""
    font = make_cff_font()
    font.reorderGlyphs(['.notdef', 'B', 'A'])
    output = BytesIO()
    font.save(output)
    assert output.getvalue()[:4] == b'OTTO'
