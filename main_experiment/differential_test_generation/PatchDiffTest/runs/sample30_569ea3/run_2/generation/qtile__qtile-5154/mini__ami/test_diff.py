from libqtile.layout.spiral import Spiral


def test_rotate_down_empty_layout_command():
    """Only Patch 1 exposes a callable rotate_down command on an empty layout."""
    layout = Spiral()
    command = layout.command("rotate_down")
    assert command is not None
    assert command(layout) is None


def test_rotate_up_empty_layout_command():
    """Only Patch 1 exposes a callable rotate_up command on an empty layout."""
    layout = Spiral()
    command = layout.command("rotate_up")
    assert command is not None
    assert command(layout) is None
