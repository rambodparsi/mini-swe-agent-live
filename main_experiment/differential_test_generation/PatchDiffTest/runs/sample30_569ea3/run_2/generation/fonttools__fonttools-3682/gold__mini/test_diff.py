from io import BytesIO
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.ttLib.reorderGlyphs import reorderGlyphs


DATA_ROOT = Path("/testbed/Tests")


def test_reorderGlyphs_keeps_notdef_first():
    """Only Patch 1 keeps .notdef first when the caller requests it last."""
    with TTFont(DATA_ROOT / 'ttLib/data/Test-Regular.ttf') as font:
        original = list(font.getGlyphOrder())
        requested = original[1:] + original[:1]
        unchanged_request = list(requested)
        reorderGlyphs(font, requested)
        assert font.getGlyphOrder() == original
        assert requested == unchanged_request


def test_TTFont_reorderGlyphs_reorders_cid_selectors():
    """Only Patch 1 moves CID font-dictionary selectors with their glyphs."""
    source = TTFont()
    source.importXML(
        DATA_ROOT / 'varLib/data/master_sparse_cff2/MasterSet_Kanji-w0.00.ttx'
    )
    binary = BytesIO()
    source.save(binary)
    source.close()
    binary.seek(0)
    with TTFont(binary) as font:
        order = font.getGlyphOrder()
        requested = order[:1] + list(reversed(order[1:]))
        top = font['CFF '].cff.topDictIndex[0]
        expected = [
            top.CharStrings.getItemAndSelector(name)[1] for name in requested
        ]
        font.reorderGlyphs(requested)
        assert top.FDSelect.gidArray == expected
