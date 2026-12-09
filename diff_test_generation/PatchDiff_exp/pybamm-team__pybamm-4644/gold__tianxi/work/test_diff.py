"""Regression coverage for the identical Symbol initialization patches.

Both patches initialize mesh to None, regardless of domains or children.
Both also remove the same domainless mesh reset during deserialization.
Consequently these assertions cannot distinguish the two patches.
"""
import pybamm


def test_domainless_symbol_initializes_mesh():
    symbol = pybamm.Symbol("domainless")
    assert symbol.mesh is None
    assert symbol.domain == []


def test_domain_symbol_initializes_mesh():
    symbol = pybamm.Symbol("domainful", domain="negative electrode")
    assert symbol.mesh is None
    assert symbol.domain == ["negative electrode"]


def test_parent_does_not_inherit_child_mesh():
    child = pybamm.Symbol("child")
    child.mesh = object()
    parent = pybamm.Symbol("parent", children=[child])
    assert parent.mesh is None
    assert child.mesh is not None


def test_reinitialization_resets_mesh():
    symbol = pybamm.Symbol("original")
    symbol.mesh = object()
    pybamm.Symbol.__init__(symbol, "replacement")
    assert symbol.mesh is None
    assert symbol.name == "replacement"
