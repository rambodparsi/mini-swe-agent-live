"""Constructor mesh defaults: passes with Patch 1, fails with Patch 2.

Patch 1 explicitly initializes both mesh attributes. Patch 2 initializes only
mesh, leaving secondary_mesh absent (or retaining its old value on reinit).
"""

import pytest
import pybamm


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"domain": "negative electrode"},
        {
            "domain": "negative particle",
            "auxiliary_domains": {"secondary": "negative electrode"},
        },
        {
            "domains": {
                "primary": ["negative particle"],
                "secondary": ["negative electrode"],
                "tertiary": ["current collector"],
            }
        },
    ],
)
def test_symbol_initializes_both_meshes(kwargs):
    symbol = pybamm.Symbol("unmeshed", **kwargs)

    assert symbol.mesh is None
    assert hasattr(symbol, "secondary_mesh")
    assert symbol.secondary_mesh is None


def test_symbol_init_resets_existing_secondary_mesh():
    symbol = pybamm.Symbol("original")
    old_mesh = object()
    symbol.mesh = old_mesh
    symbol.secondary_mesh = old_mesh

    pybamm.Symbol.__init__(symbol, "reinitialized")

    assert symbol.name == "reinitialized"
    assert symbol.mesh is None
    assert symbol.secondary_mesh is None
