import numpy as np
import pybamm
import pytest


def test_base_solver_solve_partial_initial_input_overlap():
    """Patch 1 rejects batches when only some inputs occur in initial conditions."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {state: pybamm.InputParameter("rate")}
    model.initial_conditions = {state: pybamm.InputParameter("initial")}
    model.variables = {"state": state}
    pybamm.Discretisation().process_model(model)
    with pytest.raises(pybamm.SolverError, match="Input parameters cannot appear"):
        pybamm.CasadiSolver().solve(
            model, [0, 1],
            inputs=[{"initial": 2, "rate": 1}, {"initial": 3, "rate": 2}],
        )


def test_simulation_solve_empty_input_batch():
    """Patch 2 supplies an IDAKLU input row for every empty batch entry."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {state: -state}
    model.initial_conditions = {state: pybamm.Scalar(1)}
    model.variables = {"state": state}
    simulation = pybamm.Simulation(model, solver=pybamm.IDAKLUSolver())
    solutions = simulation.solve([0, 1], inputs=[{}, {}])
    assert len(solutions) == 2
    for solution in solutions:
        np.testing.assert_allclose(solution["state"](1), np.exp(-1), rtol=1e-3)
