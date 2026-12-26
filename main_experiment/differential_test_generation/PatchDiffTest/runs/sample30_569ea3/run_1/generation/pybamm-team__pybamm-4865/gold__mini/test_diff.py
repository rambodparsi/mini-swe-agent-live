import pytest
import pybamm


def test_base_solver_solve_mixed_initial_and_rhs_inputs():
    """Patch 2 rejects mixed IC/RHS input batches that Patch 1 allows."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {state: pybamm.InputParameter("rate")}
    model.initial_conditions = {state: pybamm.InputParameter("initial")}
    pybamm.Discretisation().process_model(model)
    solver = pybamm.CasadiSolver(mode="fast")

    with pytest.raises(
        pybamm.SolverError,
        match="Input parameters cannot appear in expression for initial conditions",
    ):
        solver.solve(
            model,
            [0, 1],
            inputs=[{"initial": 1, "rate": 2}, {"initial": 1, "rate": 3}],
            nproc=1,
        )


def test_simulation_solve_forwards_mixed_input_batch():
    """Patch 2 rejects a mixed-input batch forwarded by Simulation.solve."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {state: -pybamm.InputParameter("decay") * state}
    model.initial_conditions = {state: pybamm.InputParameter("start")}
    simulation = pybamm.Simulation(
        model, solver=pybamm.CasadiSolver(mode="fast")
    )

    with pytest.raises(
        pybamm.SolverError,
        match="Input parameters cannot appear in expression for initial conditions",
    ):
        simulation.solve(
            [0, 1],
            inputs=[{"start": 2, "decay": 1}, {"start": 2, "decay": 2}],
            nproc=1,
        )
