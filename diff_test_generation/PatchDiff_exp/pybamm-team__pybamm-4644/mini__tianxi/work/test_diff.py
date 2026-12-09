"""Test the mesh defaults established by Symbol.__init__.

Patch 1 initializes secondary_mesh to None; Patch 2 leaves it absent.
BaseModel.generic_deserialise is deliberately not called, since it assigns
secondary_mesh itself and would mask the constructor difference.
"""

import pybamm
import pytest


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
    ids=["domainless", "primary", "auxiliary-domains", "domains-dictionary"],
)
def test_constructor_initializes_both_mesh_defaults(kwargs):
    symbol = pybamm.Symbol("fresh symbol", **kwargs)

    assert symbol.mesh is None
    assert hasattr(symbol, "secondary_mesh"), "Constructor must initialize secondary_mesh"
    assert symbol.secondary_mesh is None


def test_constructor_initializes_mesh_defaults_with_children():
    child = pybamm.Symbol("child")
    symbol = pybamm.Symbol("parent", children=[child])

    assert symbol.mesh is None
    assert hasattr(symbol, "secondary_mesh"), "Parent must initialize secondary_mesh"
    assert symbol.secondary_mesh is None
