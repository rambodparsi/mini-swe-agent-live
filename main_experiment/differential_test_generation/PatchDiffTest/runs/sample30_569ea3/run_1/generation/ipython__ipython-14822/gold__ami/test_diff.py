from IPython.core.inputtransformer2 import leading_indent, TransformerManager


def test_leading_indent_mixed_prefixes():
    """Shortest-prefix removal strips a tab despite incompatible space indentation."""
    assert leading_indent(['\tvalue = 1\n', '    other = 2\n']) == [
        'value = 1\n', '    other = 2\n'
    ]


def test_leading_indent_whitespace_only_line():
    """A short whitespace-only line is preserved rather than normalized."""
    assert leading_indent(['    value = 1\n', '  \n']) == [
        'value = 1\n', '  \n'
    ]


def test_check_complete_mixed_indentation():
    """Removing only the initial tab makes the suite complete rather than invalid."""
    assert TransformerManager().check_complete('\tif True:\n    pass\n') == (
        'complete', None
    )


def test_transform_cell_mixed_prefixes():
    """Mixed-prefix cleanup returns source rather than raising a tokenization error."""
    assert TransformerManager().transform_cell(
        '\tvalue = 1\n    other = 2\n'
    ) == 'value = 1\n    other = 2\n'


def test_transform_cell_literal_blank_line():
    """Whitespace within a multiline string survives cell indentation removal."""
    assert TransformerManager().transform_cell(
        '    text = """start\n  \n    end"""\n'
    ) == 'text = """start\n  \nend"""\n'
