from IPython.core.inputtransformer2 import TransformerManager, leading_indent


def test_leading_indent_preserves_unmatched_blank_whitespace():
    """Exact-prefix removal preserves blank whitespace that dedent normalizes."""
    lines = ['    x = 1\n', ' \t \n']
    assert leading_indent(lines) == ['x = 1\n', ' \t \n']


def test_check_complete_ignores_leading_comment_indentation():
    """Ignoring a flush-left comment permits the following code to be complete."""
    manager = TransformerManager()
    assert manager.check_complete('# comment\n    x = 1\n') == ('complete', None)


def test_transform_cell_removes_tabs_despite_space_continuation():
    """Exact tab prefixes are removed even when continuation spaces prevent dedent."""
    manager = TransformerManager()
    source = '\tvalue = (\n    1\n\t)\n'
    assert manager.transform_cell(source) == 'value = (\n    1\n)\n'
