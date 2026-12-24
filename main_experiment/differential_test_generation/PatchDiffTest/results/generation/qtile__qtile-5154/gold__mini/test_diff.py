import pytest

from test.layouts.test_spiral import SpiralConfig


@pytest.mark.parametrize("manager", [SpiralConfig], indirect=True)
def test_rotate_down_moves_last_window_first(manager):
    """Check the rotate_down command added only by Patch 1."""
    for name in ("one", "two", "three"):
        manager.test_window(name)
    manager.c.layout.rotate_down()
    assert manager.c.layout.info()["clients"] == ["three", "one", "two"]


@pytest.mark.parametrize("manager", [SpiralConfig], indirect=True)
def test_rotate_up_moves_first_window_last(manager):
    """Check the rotate_up command added only by Patch 1."""
    for name in ("one", "two", "three"):
        manager.test_window(name)
    manager.c.layout.rotate_up()
    assert manager.c.layout.info()["clients"] == ["two", "three", "one"]
