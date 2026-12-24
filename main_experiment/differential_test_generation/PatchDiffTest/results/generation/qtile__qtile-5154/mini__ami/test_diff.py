from libqtile.layout.spiral import Spiral


def test_rotate_down_empty_command():
    """Patch 1 exposes downward rotation on empty layouts; Patch 2 does not."""
    layout = Spiral()
    assert layout.rotate_down() is None


def test_rotate_up_empty_command():
    """Patch 1 exposes upward rotation on empty layouts; Patch 2 does not."""
    layout = Spiral()
    assert layout.rotate_up() is None
