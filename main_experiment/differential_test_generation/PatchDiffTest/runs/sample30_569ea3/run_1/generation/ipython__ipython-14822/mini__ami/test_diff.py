from IPython.core.inputtransformer2 import TransformerManager, leading_indent


def test_leading_indent_ignores_unindented_comment():
    """An unindented comment blocks dedenting only in Patch 2."""
    assert leading_indent(['# comment\n', '    x = 1\n']) == [
        '# comment\n', 'x = 1\n'
    ]


def test_leading_indent_uses_first_code_indent_not_minimum():
    """A later smaller code indent is selected only by Patch 2."""
    assert leading_indent(['    x = 1\n', '  y = 2\n']) == [
        'x = 1\n', '  y = 2\n'
    ]


def test_leading_indent_preserves_comment_only_input():
    """Patch 1 preserves indentation when there is no code line."""
    assert leading_indent(['    # comment\n']) == ['    # comment\n']


def test_check_complete_code_after_comment():
    """Ignoring a leading comment makes the indented assignment complete."""
    assert TransformerManager().check_complete('# comment\n    x = 1\n') == (
        'complete', None
    )


def test_check_complete_later_unindented_code():
    """A later unindented statement prevents cleanup only in Patch 2."""
    assert TransformerManager().check_complete('    x = 1\ny = 2\n') == (
        'complete', None
    )


def test_check_complete_suite_indentation_hint():
    """A less-indented comment changes the suggested suite indentation."""
    assert TransformerManager().check_complete('  # comment\n    if True:\n') == (
        'incomplete', 4
    )


def test_transform_cell_ignores_unindented_comment():
    """Only Patch 1 dedents code following an unindented comment."""
    assert TransformerManager().transform_cell('# comment\n    x = 1\n') == (
        '# comment\nx = 1\n'
    )


def test_transform_cell_uses_first_code_indent_not_minimum():
    """The first code indent and the minimum code indent yield different cells."""
    assert TransformerManager().transform_cell('    x = 1\n  y = 2\n') == (
        'x = 1\n  y = 2\n'
    )


def test_transform_cell_preserves_comment_only_input():
    """Only Patch 1 preserves indentation in a comment-only cell."""
    assert TransformerManager().transform_cell('    # comment\n') == (
        '    # comment\n'
    )
