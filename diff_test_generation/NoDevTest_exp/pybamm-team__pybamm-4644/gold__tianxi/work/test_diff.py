import numpy as np
import pytest
import pybamm


@pytest.mark.parametrize('domain', [None, [], ['negative electrode']])
def test_symbol_initial_mesh(domain):
    symbol = pybamm.Symbol('test', domain=domain)
    assert symbol.mesh is None


@pytest.mark.parametrize('existing_mesh', [False, True])
def test_deserialise_domainless_variable(existing_mesh):
    variable = pybamm.Symbol('test')
    mesh = object() if existing_mesh else None
    variable.mesh = mesh
    variable.secondary_mesh = object()
    properties = {
        'concatenated_rhs': pybamm.Vector(np.array([0.0])),
        'concatenated_algebraic': pybamm.Vector(np.array([])),
        'concatenated_initial_conditions': pybamm.Vector(np.array([0.0])),
        'bounds': (np.array([-np.inf]), np.array([np.inf])),
        'events': [],
        'mass_matrix': None,
        'mass_matrix_inv': None,
        'variables': {'test': variable},
        'mesh': {},
        'geometry': {},
    }
    model = pybamm.BaseModel()
    result = pybamm.BaseModel.generic_deserialise(model, properties)
    assert result is model
    assert model.variables['test'] is variable
    assert variable.mesh is mesh
    assert variable.secondary_mesh is None
    assert model.is_discretised
    assert model.len_rhs_and_alg == 1
