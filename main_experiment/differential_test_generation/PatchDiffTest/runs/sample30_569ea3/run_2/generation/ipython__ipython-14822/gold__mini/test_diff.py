from IPython.core.inputtransformer2 import TransformerManager, leading_indent


def test_leading_indent_blank_lines():
    """Patch 1 preserves whitespace-only lines that Patch 2 normalizes."""
    assert leading_indent(["   \n", "\t\n"]) == ["   \n", "\t\n"]


def test_check_complete_leading_comment():
    """Patch 1 ignores an unindented comment when dedenting code."""
    manager = TransformerManager()
    assert manager.check_complete("# heading\n    x = 1\n") == ("complete", None)


def test_transform_cell_uneven_indentation():
    """Patch 1 strips the first code prefix rather than the common prefix."""
    manager = TransformerManager()
    assert manager.transform_cell("    x = 1\n  y = 2\n") == "x = 1\n  y = 2\n"
