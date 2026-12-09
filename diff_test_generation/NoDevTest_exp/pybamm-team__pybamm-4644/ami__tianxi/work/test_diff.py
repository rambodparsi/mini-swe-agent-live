import numpy as np
import pytest

import pybamm


@pytest.mark.parametrize(
    "make_symbol",
    [
        lambda: pybamm.Symbol("domainless"),
        lambda: pybamm.Scalar(2),
        lambda: pybamm.Variable("domainless variable"),
        lambda: pybamm.StateVector(slice(0, 1)),
    ],
    ids=["symbol", "scalar", "variable", "state_vector"],
)
def test_deserialise_preserves_existing_mesh_on_domainless_symbol(make_symbol):
    variable = make_symbol()
    assert variable.domain == []
    assert variable.mesh is None
    existing_mesh = object()
    variable.mesh = existing_mesh

    properties = {
        "concatenated_rhs": pybamm.Vector(np.array([0.0])),
        "concatenated_algebraic": pybamm.Vector(np.array([])),
        "concatenated_initial_conditions": pybamm.Vector(np.array([0.0])),
        "bounds": (np.array([-np.inf]), np.array([np.inf])),
        "events": [],
        "mass_matrix": None,
        "mass_matrix_inv": None,
        "variables": {"output": variable},
        "mesh": {},
        "geometry": {},
    }
    model = pybamm.BaseModel()
    result = pybamm.BaseModel.generic_deserialise(model, properties)

    assert result is model
    assert result.is_discretised
    assert result.variables["output"] is variable
    assert variable.secondary_mesh is None
    assert variable.mesh is existing_mesh
