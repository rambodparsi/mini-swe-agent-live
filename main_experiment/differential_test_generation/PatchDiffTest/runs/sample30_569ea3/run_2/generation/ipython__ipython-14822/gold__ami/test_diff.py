from IPython.core.inputtransformer2 import TransformerManager, leading_indent


def test_leading_indent_mixed_whitespace():
    """Shortest indentation removal differs from shared-prefix dedentation."""
    assert leading_indent(['    x = 1\n', '\ty = 2\n']) == [
        '    x = 1\n', 'y = 2\n'
    ]


def test_leading_indent_whitespace_only_line():
    """Patch 1 preserves a blank line shorter than the removed indentation."""
    assert leading_indent(['    x = 1\n', '  \n', '    y = 2\n']) == [
        'x = 1\n', '  \n', 'y = 2\n'
    ]


def test_check_complete_mixed_comment_indentation():
    """Different comment indentation prevents common-prefix dedentation only."""
    assert TransformerManager().check_complete('\tx = 1\n    # comment\n') == (
        'complete', None
    )


def test_transform_cell_mixed_whitespace():
    """Cell cleanup strips the shortest tab prefix only in Patch 1."""
    assert TransformerManager().transform_cell('    x = 1\n\ty = 2\n') == (
        '    x = 1\ny = 2\n'
    )


def test_transform_cell_whitespace_only_line():
    """Cell cleanup preserves short whitespace-only lines only in Patch 1."""
    assert TransformerManager().transform_cell('    x = 1\n  \n    y = 2\n') == (
        'x = 1\n  \ny = 2\n'
    )
