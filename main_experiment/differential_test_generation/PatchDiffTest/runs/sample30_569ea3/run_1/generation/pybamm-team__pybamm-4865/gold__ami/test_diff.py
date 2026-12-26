import numpy as np
import pybamm


def make_model(rate, start):
    model = pybamm.BaseModel()
    y = pybamm.Variable("y")
    model.rhs = {y: rate}
    model.initial_conditions = {y: start}
    model.variables = {"y": y}
    return model


def test_BaseSolver_solve_unprocessed_batch():
    """Patch 1 solves unprocessed batches; Patch 2 dereferences missing ICs."""
    model = make_model(pybamm.InputParameter("rate"), 2)
    sol = pybamm.CasadiSolver(mode="fast").solve(
        model, [0, 1], inputs=[{"rate": 3}, {"rate": 4}], nproc=1
    )
    assert len(sol) == 2
    np.testing.assert_allclose(
        [s["y"].entries[[0, -1]] for s in sol], [[2, 5], [2, 6]], atol=1e-6
    )


def test_BaseSolver_solve_empty_input_batch():
    """Patch 2 supplies one empty IDAKLU input row per requested solve."""
    sol = pybamm.IDAKLUSolver().solve(
        make_model(1, 2), [0, 1], inputs=[{}, {}], t_interp=[0, 1]
    )
    assert len(sol) == 2
    np.testing.assert_allclose(
        [s["y"].entries for s in sol], [[2, 3], [2, 3]], atol=1e-6
    )


def test_Simulation_solve_mixed_initial_condition_batch():
    """Patch 2 permits mixed IC/RHS batches that Patch 1 rejects."""
    model = make_model(pybamm.InputParameter("rate"), pybamm.InputParameter("start"))
    sim = pybamm.Simulation(model, solver=pybamm.CasadiSolver(mode="fast"))
    sol = sim.solve(
        [0, 1], inputs=[{"start": 2, "rate": 3}, {"start": 2, "rate": 4}],
        nproc=1,
    )
    assert len(sol) == 2
    np.testing.assert_allclose(
        [s["y"].entries[[0, -1]] for s in sol], [[2, 5], [2, 6]], atol=1e-6
    )
