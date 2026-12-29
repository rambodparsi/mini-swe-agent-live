import pybamm
import pytest


def test_base_solver_solve_batch_with_partial_initial_condition_dependence():
    """Patch 2 rejects mixed IC/RHS inputs whereas Patch 1 allows them."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {state: pybamm.InputParameter("rate")}
    model.initial_conditions = {state: pybamm.InputParameter("initial")}
    pybamm.Discretisation().process_model(model)
    solver = pybamm.IDAKLUSolver()
    with pytest.raises(pybamm.SolverError, match="Input parameters cannot appear"):
        solver.solve(
            model,
            [0, 1],
            inputs=[{"initial": 1.0, "rate": 0.1},
                    {"initial": 2.0, "rate": 0.2}],
        )


def test_simulation_solve_batch_with_constant_name_collision():
    """Patch 2 rejects an RHS input sharing a constant IC node's name."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {
        state: pybamm.InputParameter("Column vector of length 1") + pybamm.InputParameter("rate")
    }
    model.initial_conditions = {state: 1.0}
    simulation = pybamm.Simulation(model, solver=pybamm.IDAKLUSolver())
    with pytest.raises(pybamm.SolverError, match="Input parameters cannot appear"):
        simulation.solve(
            [0, 1],
            inputs=[{"Column vector of length 1": 0.1, "rate": 0.2},
                    {"Column vector of length 1": 0.3, "rate": 0.4}],
        )
