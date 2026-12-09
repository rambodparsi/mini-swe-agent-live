"""Regression tests for mesh initialization in Symbol.__init__."""

import pytest

import pybamm


@pytest.mark.parametrize(
    "domains",
    [
        None,
        {"primary": ["negative electrode"]},
        {
            "primary": ["negative particle"],
            "secondary": ["negative electrode"],
        },
    ],
)
def test_base_symbol_initializes_both_meshes(domains):
    symbol = pybamm.Symbol("unprocessed", domains=domains)
    assert symbol.mesh is None
    assert symbol.secondary_mesh is None


@pytest.mark.parametrize(
    "factory",
    [
        lambda: pybamm.Scalar(2),
        lambda: pybamm.Variable("concentration"),
        lambda: pybamm.Parameter("coefficient"),
        lambda: pybamm.InputParameter("input"),
    ],
    ids=["scalar", "variable", "parameter", "input-parameter"],
)
def test_subclasses_inherit_secondary_mesh_initialization(factory):
    symbol = factory()
    assert symbol.mesh is None
    assert symbol.secondary_mesh is None


def test_parent_initializes_its_own_meshes():
    child = pybamm.Symbol("child")
    child.mesh = object()
    child.secondary_mesh = object()
    parent = pybamm.Symbol("parent", children=[child])
    assert parent.mesh is None
    assert parent.secondary_mesh is None
    assert child.mesh is not None
    assert child.secondary_mesh is not None


def test_meshes_available_during_debug_shape_check(monkeypatch):
    class ShapeCheckedSymbol(pybamm.Symbol):
        def test_shape(self):
            assert self.mesh is None
            assert self.secondary_mesh is None
            self.shape_checked = True

    monkeypatch.setattr(pybamm.settings, "debug_mode", True)
    symbol = ShapeCheckedSymbol("shape-checked")
    assert symbol.shape_checked is True
