from io import BytesIO
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont
from fontTools.ttLib.reorderGlyphs import reorderGlyphs


TESTS = Path("Tests")


def call_reorder(font, order, entrypoint):
    if entrypoint == 'standalone':
        reorderGlyphs(font, order)
    else:
        font.reorderGlyphs(order)


@pytest.mark.parametrize('entrypoint', ['standalone', 'method'])
def test_reorderGlyphs_notdef_position(entrypoint):
    """Patch 1 moves .notdef to GID zero; Patch 2 honors its requested position."""
    with TTFont(TESTS / 'ttLib' / 'data' / 'Test-Regular.ttf') as font:
        original = font.getGlyphOrder()
        requested = list(reversed(original[1:])) + ['.notdef']
        saved_request = list(requested)
        call_reorder(font, requested, entrypoint)
        assert font.getGlyphOrder() == ['.notdef'] + list(reversed(original[1:]))
        assert requested == saved_request


@pytest.mark.parametrize('entrypoint', ['standalone', 'method'])
def test_reorderGlyphs_cid_selectors(entrypoint):
    """Patch 1 permutes CID FDSelect with glyphs; Patch 2 leaves its old order."""
    source = TTFont()
    source.importXML(
        TESTS / 'varLib' / 'data' / 'master_sparse_cff2' / 'MasterSet_Kanji-w0.00.ttx'
    )
    binary = BytesIO()
    source.save(binary)
    source.close()
    binary.seek(0)
    with TTFont(binary) as font:
        requested = list(font.getGlyphOrder())
        requested[1], requested[3] = requested[3], requested[1]
        call_reorder(font, requested, entrypoint)
        assert list(font['CFF '].cff.topDictIndex[0].FDSelect.gidArray) == [
            0, 1, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1
        ]
