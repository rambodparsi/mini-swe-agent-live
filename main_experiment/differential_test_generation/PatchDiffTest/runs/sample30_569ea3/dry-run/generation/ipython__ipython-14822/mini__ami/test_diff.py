from IPython.core.inputtransformer2 import TransformerManager, leading_indent


def test_leading_indent_unindented_comment():
    """An unindented comment blocks dedenting only in Patch 2."""
    assert leading_indent(["# header\n", "    value = 1\n"]) == [
        "# header\n", "value = 1\n"
    ]


def test_leading_indent_shorter_later_code():
    """Patch 1 uses the first code indent rather than the minimum indent."""
    assert leading_indent(["    first = 1\n", "  second = 2\n"]) == [
        "first = 1\n", "  second = 2\n"
    ]


def test_leading_indent_comments_only():
    """Patch 1 preserves indentation when no code line exists."""
    lines = ["    # first\n", "      # second\n"]
    assert leading_indent(lines) == ["    # first\n", "      # second\n"]


def test_check_complete_comment_before_indented_assignment():
    """Ignoring the header comment makes the indented assignment complete."""
    assert TransformerManager().check_complete("# header\n    value = 1\n") == (
        "complete", None
    )


def test_transform_cell_shorter_later_code():
    """Cell cleanup uses the first code prefix instead of the minimum prefix."""
    assert TransformerManager().transform_cell(
        "    first = 1\n  second = 2\n"
    ) == "first = 1\n  second = 2\n"
