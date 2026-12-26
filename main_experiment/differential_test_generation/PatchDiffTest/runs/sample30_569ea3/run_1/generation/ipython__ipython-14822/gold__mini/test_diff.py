from IPython.core.inputtransformer2 import TransformerManager, leading_indent


def test_leading_indent_ignores_comment_margin():
    """Distinguish ignoring a leading comment from including its margin."""
    lines = ['# heading\n', '    value = 1\n']
    assert leading_indent(lines) == ['# heading\n', 'value = 1\n']


def test_leading_indent_selectively_removes_first_code_prefix():
    """Distinguish first-code prefix removal from a shared minimum margin."""
    lines = ['    first = 1\n', 'second = 2\n']
    assert leading_indent(lines) == ['first = 1\n', 'second = 2\n']


def test_leading_indent_normalizes_whitespace_only_lines():
    """Distinguish blank-line normalization from preserving whitespace-only input."""
    assert leading_indent(['    \n', '\t\n']) == ['\n', '\n']


def test_check_complete_comment_before_indented_code():
    """Distinguish completion after ignoring a leading comment's empty margin."""
    cell = '# heading\n    value = 1\n'
    assert TransformerManager().check_complete(cell) == ('complete', None)


def test_check_complete_uneven_top_level_indentation():
    """Distinguish completion after selectively unindenting the first statement."""
    cell = '    first = 1\nsecond = 2\n'
    assert TransformerManager().check_complete(cell) == ('complete', None)


def test_transform_cell_comment_before_indented_code():
    """Distinguish transformed code when the leading comment has no indentation."""
    cell = '# heading\n    value = 1\n'
    assert TransformerManager().transform_cell(cell) == '# heading\nvalue = 1\n'


def test_transform_cell_uneven_top_level_indentation():
    """Distinguish selective first-line unindenting from common-margin removal."""
    cell = '    first = 1\nsecond = 2\n'
    assert TransformerManager().transform_cell(cell) == 'first = 1\nsecond = 2\n'
