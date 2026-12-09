"""Regression tests for mesh preservation during model deserialisation."""

import numpy as np
import pytest
import pybamm


@pytest.mark.parametrize(
    "make_variable",
    [
        lambda: pybamm.Symbol("domainless"),
        lambda: pybamm.Scalar(2),
        lambda: pybamm.Vector(np.array([1.0, 2.0])),
        lambda: pybamm.StateVector(slice(0, 1)),
    ],
    ids=["symbol", "scalar", "vector", "state-vector"],
)
def test_deserialisation_preserves_existing_domainless_mesh(make_variable):
    variable = make_variable()
    assert variable.domain == []
    assert variable.mesh is None
    existing_mesh = object()
    variable.mesh = existing_mesh
    variable.secondary_mesh = object()

    properties = {
        "concatenated_rhs": pybamm.Vector(np.array([0.0])),
        "concatenated_algebraic": pybamm.Vector(np.array([])),
        "concatenated_initial_conditions": pybamm.Vector(np.array([1.0])),
        "bounds": (np.array([-np.inf]), np.array([np.inf])),
        "events": [],
        "mass_matrix": None,
        "mass_matrix_inv": None,
        "variables": {"output": variable},
        "mesh": {},
        "geometry": {},
    }
    instance = pybamm.BaseModel()
    restored = pybamm.BaseModel.generic_deserialise(instance, properties)

    assert restored is instance
    assert restored.is_discretised
    assert restored.variables["output"] is variable
    assert restored.variables["output"].mesh is existing_mesh
    assert restored.variables["output"].secondary_mesh is None
