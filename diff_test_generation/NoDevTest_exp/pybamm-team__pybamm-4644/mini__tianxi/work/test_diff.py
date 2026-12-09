"""Regression tests for mesh defaults and deserialization mesh cleanup."""

import pybamm
import pytest


@pytest.mark.parametrize(
    "factory",
    [
        lambda: pybamm.Symbol("symbol"),
        lambda: pybamm.Scalar(2),
        lambda: pybamm.Variable("variable"),
        lambda: pybamm.Parameter("parameter"),
        lambda: pybamm.StateVector(slice(0, 1)),
        lambda: pybamm.Vector([1, 2]),
        lambda: pybamm.Variable("spatial", domain="negative electrode"),
        lambda: pybamm.Variable(
            "particle",
            domain="negative particle",
            auxiliary_domains={"secondary": "negative electrode"},
        ),
    ],
    ids=["symbol", "scalar", "variable", "parameter", "state", "vector",
         "primary-domain", "secondary-domain"],
)
def test_new_symbols_have_unassigned_secondary_mesh(factory):
    symbol = factory()
    assert symbol.mesh is None
    assert hasattr(symbol, "secondary_mesh")
    assert symbol.secondary_mesh is None


@pytest.mark.parametrize(
    "factory",
    [lambda: pybamm.Scalar(1), lambda: pybamm.StateVector(slice(0, 1))],
    ids=["scalar", "state"],
)
def test_deserialise_clears_mesh_on_domainless_variable(factory):
    variable = factory()
    variable.mesh = object()
    variable.secondary_mesh = object()
    properties = {
        "concatenated_rhs": pybamm.Vector([0]),
        "concatenated_algebraic": pybamm.Vector([]),
        "concatenated_initial_conditions": pybamm.Vector([1]),
        "bounds": ([-float("inf")], [float("inf")]),
        "events": [],
        "mass_matrix": pybamm.Matrix([[1]]),
        "mass_matrix_inv": pybamm.Matrix([[1]]),
        "variables": {"output": variable},
        "mesh": {},
        "geometry": {},
    }
    model = pybamm.BaseModel.generic_deserialise(pybamm.BaseModel(), properties)
    assert model.is_discretised
    assert model.variables["output"] is variable
    assert variable.secondary_mesh is None
    assert variable.mesh is None
