from IPython.core.inputtransformer2 import leading_indent, TransformerManager


def test_leading_indent_mixed_prefixes():
    """Only Patch 1 removes the shortest indent when prefixes disagree."""
    assert leading_indent(["\tx = 1\n", "    y = 2\n"]) == ["x = 1\n", "    y = 2\n"]


def test_leading_indent_whitespace_only_line():
    """Patch 1 preserves whitespace-only lines beside unindented content."""
    assert leading_indent(["x = 1\n", " \t \n"]) == ["x = 1\n", " \t \n"]


def test_check_complete_mixed_prefix_block():
    """Removing only the header's tab changes block completeness."""
    assert TransformerManager().check_complete("\tif True:\n    pass\n") == ("complete", None)


def test_transform_cell_mixed_prefixes():
    """Cell cleanup removes a non-common shortest prefix only in Patch 1."""
    assert TransformerManager().transform_cell("\tx = 1\n    y = 2\n") == "x = 1\n    y = 2\n"


def test_transform_cell_blank_line_in_literal():
    """Patch 1 preserves spaces on a blank line inside a multiline literal."""
    code = 'value = """first\n   \nlast"""\n'
    assert TransformerManager().transform_cell(code) == code
