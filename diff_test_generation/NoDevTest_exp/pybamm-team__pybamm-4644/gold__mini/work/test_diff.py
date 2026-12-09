"""Regression tests for mesh defaults and domainless deserialization."""

import numpy as np
import pytest
import pybamm


@pytest.mark.parametrize(
    "factory",
    [
        lambda: pybamm.Symbol("plain"),
        lambda: pybamm.Symbol("spatial", domain="negative electrode"),
        lambda: pybamm.Scalar(2),
        lambda: pybamm.Variable("v"),
        lambda: pybamm.Vector([1, 2]),
        lambda: pybamm.Parameter("p"),
    ],
    ids=["base", "domainful", "scalar", "variable", "vector", "parameter"],
)
def test_new_symbols_have_both_mesh_defaults(factory):
    symbol = factory()
    assert symbol.mesh is None
    assert hasattr(symbol, "secondary_mesh")
    assert symbol.secondary_mesh is None


@pytest.mark.parametrize("factory", [lambda: pybamm.Symbol("v"), lambda: pybamm.Scalar(3)])
def test_deserialise_clears_stale_mesh_for_domainless_variable(factory):
    variable = factory()
    variable.mesh = object()
    variable.secondary_mesh = object()
    properties = {
        "concatenated_rhs": pybamm.Vector([0]),
        "concatenated_algebraic": pybamm.Vector(np.empty(0)),
        "concatenated_initial_conditions": pybamm.Vector([0]),
        "bounds": (np.array([-np.inf]), np.array([np.inf])),
        "events": [],
        "mass_matrix": None,
        "mass_matrix_inv": None,
        "variables": {"saved variable": variable},
        "mesh": {},
        "geometry": {},
    }
    model = pybamm.BaseModel()
    result = pybamm.BaseModel.generic_deserialise(model, properties)
    assert result is model
    assert result.variables["saved variable"] is variable
    assert variable.mesh is None
    assert variable.secondary_mesh is None
    assert result.is_discretised
