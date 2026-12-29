from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.ttLib.reorderGlyphs import reorderGlyphs


DATA = Path("/testbed/Tests/ttLib/data")


def test_reorderGlyphs_restores_notdef_to_zero():
    """The standalone function normalizes a permutation moving .notdef last."""
    with TTFont(DATA / "Test-Regular.ttf") as font:
        original = font.getGlyphOrder()[:]
        requested = original[1:] + original[:1]
        reorderGlyphs(font, requested)
        assert font.getGlyphOrder() == original


def test_ttfont_reorderGlyphs_restores_notdef_to_zero():
    """The TTFont method normalizes a permutation moving .notdef last."""
    with TTFont(DATA / "Test-Regular.ttf") as font:
        original = font.getGlyphOrder()[:]
        requested = original[1:] + original[:1]
        font.reorderGlyphs(requested)
        assert font.getGlyphOrder() == original


def test_reorderGlyphs_keeps_complete_cff_charset():
    """An identity CFF reorder retains .notdef in the public charset."""
    with TTFont(DATA / "IBMPlexSans-Bold.subset.otf") as font:
        requested = font.getGlyphOrder()[:]
        reorderGlyphs(font, requested)
        assert font["CFF "].cff.topDictIndex[0].charset == requested


def test_ttfont_reorderGlyphs_keeps_complete_cff_charset():
    """The TTFont CFF identity reorder retains .notdef in its charset."""
    with TTFont(DATA / "IBMPlexSans-Bold.subset.otf") as font:
        requested = font.getGlyphOrder()[:]
        font.reorderGlyphs(requested)
        assert font["CFF "].cff.topDictIndex[0].charset == requested
