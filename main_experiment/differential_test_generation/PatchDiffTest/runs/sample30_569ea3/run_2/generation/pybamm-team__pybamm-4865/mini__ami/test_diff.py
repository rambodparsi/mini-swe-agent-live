import numpy as np
import pybamm


def model_no_inputs():
    model = pybamm.BaseModel()
    y = pybamm.Variable('y')
    model.rhs = {y: -y}
    model.initial_conditions = {y: 1}
    model.variables = {'y': y}
    return model


def test_base_solver_solve_fresh_input_list():
    """Check a fresh model can be solved with a list containing empty inputs."""
    solutions = pybamm.CasadiSolver().solve(
        model_no_inputs(), [0, 1], inputs=[{}, {}], nproc=1
    )
    assert len(solutions) == 2
    np.testing.assert_allclose(solutions[0]['y'](1), np.exp(-1), rtol=1e-4)


def test_simulation_solve_empty_batch():
    """Check Simulation forwards multiple empty input dictionaries to IDAKLU."""
    sim = pybamm.Simulation(model_no_inputs(), solver=pybamm.IDAKLUSolver())
    solutions = sim.solve([0, 1], inputs=[{}, {}])
    assert len(solutions) == 2
    for solution in solutions:
        np.testing.assert_allclose(solution['y'](1), np.exp(-1), rtol=1e-3)
