import pybamm


def test_BaseSolver_solve_via_Simulation_solve_empty_input_batch():
    """Patch 2 supports two empty-input IDAKLU solves; Patch 1 rejects their row count."""
    model = pybamm.BaseModel()
    y = pybamm.Variable("y")
    model.rhs = {y: -y}
    model.initial_conditions = {y: 1}
    model.variables = {"y": y}
    simulation = pybamm.Simulation(model, solver=pybamm.IDAKLUSolver())

    solutions = simulation.solve([0, 1], inputs=[{}, {}])

    assert len(solutions) == 2
