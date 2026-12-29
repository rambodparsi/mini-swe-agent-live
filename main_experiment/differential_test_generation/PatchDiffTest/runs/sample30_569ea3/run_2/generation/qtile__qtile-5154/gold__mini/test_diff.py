from libqtile.layout.spiral import Spiral


def test_rotate_down_empty_layout():
    """Patch 1 exposes rotate_down as a no-op on an empty layout."""
    layout = Spiral()
    layout.rotate_down()


def test_rotate_up_empty_layout():
    """Patch 1 exposes rotate_up as a no-op on an empty layout."""
    layout = Spiral()
    layout.rotate_up()
