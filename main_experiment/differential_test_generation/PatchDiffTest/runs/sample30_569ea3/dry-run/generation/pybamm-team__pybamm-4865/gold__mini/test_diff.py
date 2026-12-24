import pytest
import pybamm


def test_base_solver_solve_initial_vector_name_collision():
    """Patch 2 rejects partial node-name overlap even without input-dependent ICs."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    initial = pybamm.Vector([1])
    model.rhs = {
        state: pybamm.InputParameter(initial.name) + pybamm.InputParameter("rate")
    }
    model.initial_conditions = {state: initial}
    model.variables = {"state": state}
    pybamm.Discretisation().process_model(model)
    solver = pybamm.CasadiSolver(mode="fast")
    inputs = [{initial.name: 2, "rate": 3}, {initial.name: 4, "rate": 5}]

    with pytest.raises(
        pybamm.SolverError,
        match="Input parameters cannot appear in expression for initial conditions",
    ):
        solver.solve(model, [0, 1], inputs=inputs, nproc=1)


def test_simulation_solve_mixed_initial_and_rhs_inputs():
    """Patch 2 rejects a batch with both initial-state and RHS-only inputs."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {state: pybamm.InputParameter("rate")}
    model.initial_conditions = {state: pybamm.InputParameter("initial")}
    model.variables = {"state": state}
    simulation = pybamm.Simulation(model, solver=pybamm.CasadiSolver(mode="fast"))

    with pytest.raises(
        pybamm.SolverError,
        match="Input parameters cannot appear in expression for initial conditions",
    ):
        simulation.solve(
            [0, 1],
            inputs=[{"initial": 1, "rate": 2}, {"initial": 1, "rate": 3}],
            nproc=1,
        )
