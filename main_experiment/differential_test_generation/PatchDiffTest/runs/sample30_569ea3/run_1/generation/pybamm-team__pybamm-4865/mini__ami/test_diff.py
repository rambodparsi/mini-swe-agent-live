import numpy as np
import pybamm


def make_model():
    model = pybamm.BaseModel()
    y = pybamm.Variable('y')
    model.rhs = {y: -y}
    model.initial_conditions = {y: 1}
    model.variables = {'y': y}
    return model


def test_BaseSolver_solve_fresh_empty_input_batch():
    """Only Patch 1 skips traversing absent initial conditions for a fresh batch."""
    sols = pybamm.CasadiSolver().solve(make_model(), [0, 1], inputs=[{}, {}], nproc=1)
    assert len(sols) == 2
    for sol in sols:
        np.testing.assert_allclose(sol['y'](1), np.exp(-1), rtol=1e-3)


def test_Simulation_solve_empty_input_batch():
    """Simulation forwards input-free batches to the changed IDAKLU allocation."""
    sim = pybamm.Simulation(make_model(), solver=pybamm.IDAKLUSolver())
    sols = sim.solve([0, 1], inputs=[{}, {}])
    assert len(sols) == 2
    for sol in sols:
        np.testing.assert_allclose(sol['y'](1), np.exp(-1), rtol=1e-3)
