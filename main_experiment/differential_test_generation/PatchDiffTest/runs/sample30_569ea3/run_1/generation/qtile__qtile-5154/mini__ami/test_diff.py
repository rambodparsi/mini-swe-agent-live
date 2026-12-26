from types import SimpleNamespace

from libqtile.layout.spiral import Spiral


class Group:
    name = 'rotation-test'

    def __init__(self):
        self.relayouts = 0

    def layout_all(self):
        self.relayouts += 1


def make_layout():
    group = Group()
    layout = Spiral().clone(group)
    for name in ('alpha', 'beta', 'gamma'):
        layout.add_client(SimpleNamespace(name=name))
    return layout, group


def test_rotate_down_order():
    """Check the last-to-first rotation added only by Patch 1."""
    layout, group = make_layout()
    layout.rotate_down()
    assert layout.info()["clients"] == ["alpha", "gamma", "beta"]
    assert group.relayouts == 1


def test_rotate_up_order():
    """Check the first-to-last rotation added only by Patch 1."""
    layout, group = make_layout()
    layout.rotate_up()
    assert layout.info()["clients"] == ["beta", "alpha", "gamma"]
    assert group.relayouts == 1
