from io import BytesIO
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.ttLib.reorderGlyphs import reorderGlyphs


def make_cff_font():
    path = Path('Tests/subset/data/TestOTF-Regular.ttx')
    font = TTFont()
    font.importXML(path)
    data = BytesIO()
    font.save(data)
    data.seek(0)
    return TTFont(data)


def test_reorderGlyphs_notdef_position():
    """The module entry point normalizes a permutation moving .notdef last."""
    font = TTFont()
    font.setGlyphOrder(['.notdef', 'A', 'B'])
    requested = ['B', 'A', '.notdef']
    reorderGlyphs(font, requested)
    assert font.getGlyphOrder() == ['.notdef', 'B', 'A']
    assert requested == ['B', 'A', '.notdef']


def test_TTFont_reorderGlyphs_notdef_position():
    """The TTFont entry point normalizes a permutation moving .notdef last."""
    font = TTFont()
    font.setGlyphOrder(['.notdef', 'A', 'B'])
    requested = ['B', 'A', '.notdef']
    font.reorderGlyphs(requested)
    assert font.getGlyphOrder() == ['.notdef', 'B', 'A']
    assert requested == ['B', 'A', '.notdef']


def test_reorderGlyphs_cff_charset():
    """The module entry point includes glyph zero in the reordered CFF charset."""
    font = make_cff_font()
    requested = ['.notdef', 'C', 'B', 'A']
    reorderGlyphs(font, requested)
    assert font['CFF '].cff.topDictIndex[0].charset == requested


def test_TTFont_reorderGlyphs_cff_charset():
    """The TTFont entry point includes glyph zero in the reordered CFF charset."""
    font = make_cff_font()
    requested = ['.notdef', 'C', 'B', 'A']
    font.reorderGlyphs(requested)
    assert font['CFF '].cff.topDictIndex[0].charset == requested
