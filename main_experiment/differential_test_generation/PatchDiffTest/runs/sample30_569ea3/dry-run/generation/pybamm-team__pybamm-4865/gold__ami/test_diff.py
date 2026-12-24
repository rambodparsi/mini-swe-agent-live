import numpy as np
import pytest
import pybamm


def test_BaseSolver_solve_mixed_initial_and_rate_inputs():
    """Patch 1 rejects batches with only some inputs in initial conditions."""
    model = pybamm.BaseModel()
    y = pybamm.Variable("y")
    model.rhs = {y: pybamm.InputParameter("rate")}
    model.initial_conditions = {y: pybamm.InputParameter("initial")}
    model.variables = {"y": y}
    pybamm.Discretisation().process_model(model)
    solver = pybamm.CasadiSolver(mode="fast")
    with pytest.raises(
        pybamm.SolverError,
        match="Input parameters cannot appear in expression for initial conditions",
    ):
        solver.solve(
            model,
            [0, 1],
            inputs=[{"initial": 1, "rate": 2}, {"initial": 3, "rate": 4}],
            nproc=1,
        )


def test_Simulation_solve_input_free_batch():
    """Patch 2 returns every IDAKLU solution for an input-free batch."""
    model = pybamm.BaseModel()
    y = pybamm.Variable("y")
    model.rhs = {y: -y}
    model.initial_conditions = {y: pybamm.Scalar(1)}
    model.variables = {"y": y}
    sim = pybamm.Simulation(model, solver=pybamm.IDAKLUSolver())
    solutions = sim.solve([0, 1], inputs=[{}, {}])
    assert len(solutions) == 2
    for solution in solutions:
        np.testing.assert_allclose(solution["y"](1), np.exp(-1), rtol=1e-3)


def test_BaseSolver_solve_undiscretised_input_batch():
    """Patch 1 allows batched inputs before automatic model discretisation."""
    model = pybamm.BaseModel()
    y = pybamm.Variable("y")
    model.rhs = {y: pybamm.InputParameter("rate")}
    model.initial_conditions = {y: pybamm.Scalar(1)}
    model.variables = {"y": y}
    solutions = pybamm.CasadiSolver(mode="fast").solve(
        model, [0, 1], inputs=[{"rate": 1}, {"rate": 2}], nproc=1
    )
    assert len(solutions) == 2
    np.testing.assert_allclose(
        [solution["y"](1) for solution in solutions], [2, 3], rtol=1e-6
    )
