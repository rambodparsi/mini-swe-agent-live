from IPython.core.inputtransformer2 import TransformerManager, leading_indent


def test_leading_indent_ignores_unindented_comment():
    """An unindented leading comment blocks dedenting only in Patch 2."""
    lines = ['# comment\n', '    x = 1\n']
    assert leading_indent(lines) == ['# comment\n', 'x = 1\n']


def test_leading_indent_preserves_comment_only_input():
    """Only Patch 1 leaves indentation untouched when there is no code."""
    lines = ['    # first\n', '      # second\n']
    assert leading_indent(lines) == ['    # first\n', '      # second\n']


def test_leading_indent_uses_first_code_not_minimum():
    """Patch 1 selects the first code indent rather than a later smaller one."""
    lines = ['    x = 1\n', '  y = 2\n']
    assert leading_indent(lines) == ['x = 1\n', '  y = 2\n']


def test_check_complete_assignment_after_comment():
    """Only Patch 1 normalizes the commented assignment to complete code."""
    manager = TransformerManager()
    assert manager.check_complete('# comment\n    x = 1\n') == ('complete', None)


def test_check_complete_pending_suite_indent_suggestion():
    """Patch 1 suggests four spaces for the normalized unfinished suite."""
    manager = TransformerManager()
    assert manager.check_complete('# header\n    if True:\n') == ('incomplete', 4)


def test_transform_cell_preserves_comment_only_indentation():
    """Patch 1 preserves comment-only cell whitespace instead of dedenting it."""
    manager = TransformerManager()
    assert manager.transform_cell('    # first\n      # second\n') == (
        '    # first\n      # second\n'
    )


def test_transform_cell_uses_first_code_indent():
    """Patch 1 strips the first code prefix rather than the minimum prefix."""
    manager = TransformerManager()
    assert manager.transform_cell('    x = 1\n  y = 2\n') == 'x = 1\n  y = 2\n'
