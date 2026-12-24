from io import BytesIO
from pathlib import Path
import xml.etree.ElementTree as ET

from fontTools.ttLib import TTFont
from fontTools.ttLib.reorderGlyphs import reorderGlyphs


def test_reorderGlyphs_normalizes_missing_glyph_position():
    """The standalone function moves .notdef first rather than honoring its requested position."""
    font = TTFont()
    font.setGlyphOrder([".notdef", "A", "B"])
    requested = ["B", ".notdef", "A"]

    reorderGlyphs(font, requested)

    assert font.getGlyphOrder() == [".notdef", "B", "A"]
    assert requested == ["B", ".notdef", "A"]


def test_ttfont_reorderGlyphs_reorders_cid_font_selectors():
    """The TTFont method reorders CFF FDSelect entries when differently selected glyphs move."""
    path = Path("Tests/subset/data/TestCID-Regular.ttx")
    xml = ET.parse(path)
    glyph = xml.find("./CFF/CFFFont/CharStrings/CharString[@name='cid00001']")
    glyph.set("fdSelectIndex", "0")
    font = TTFont()
    font.importXML(BytesIO(ET.tostring(xml.getroot())))
    binary = BytesIO()
    font.save(binary)
    binary.seek(0)
    font = TTFont(binary)

    font.reorderGlyphs([".notdef", "cid00002", "cid00001", "cid00003"])

    assert font["CFF "].cff.topDictIndex[0].FDSelect.gidArray == [0, 1, 0, 1]
