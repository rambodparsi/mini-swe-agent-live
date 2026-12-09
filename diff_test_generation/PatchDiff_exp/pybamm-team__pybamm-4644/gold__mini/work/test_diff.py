"""Constructor mesh defaults: Patch 2 supplies both; Patch 1 supplies only mesh.

These tests inspect symbols before discretisation or model deserialisation can
assign mesh attributes. Thus Patch 1's BaseModel change cannot mask the missing
secondary_mesh constructor default.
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
        {"domains": {"primary": ["separator"]}},
        {
            "domains": {
                "primary": ["negative particle"],
                "secondary": ["negative electrode"],
                "tertiary": ["current collector"],
            }
        },
    ],
    ids=["domainless", "primary", "legacy-auxiliary", "domains-primary", "domains-auxiliary"],
)
def test_symbol_initializes_both_mesh_defaults(kwargs):
    symbol = pybamm.Symbol("fresh symbol", **kwargs)

    assert symbol.mesh is None
    # An absent attribute is not equivalent to a declared, unassigned mesh.
    assert hasattr(symbol, "secondary_mesh")
    assert symbol.secondary_mesh is None


def test_parent_constructor_initializes_secondary_mesh_independently_of_children():
    child = pybamm.Symbol("child")
    child.secondary_mesh = object()

    parent = pybamm.Symbol("parent", children=[child])

    assert parent.children[0] is child
    assert parent.mesh is None
    assert hasattr(parent, "secondary_mesh")
    assert parent.secondary_mesh is None
    assert child.secondary_mesh is not None
