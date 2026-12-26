import pybamm
from pybamm.expression_tree.operations.serialise import Serialise


def test_Symbol_init_secondary_mesh():
    """Only Patch 1 initializes secondary_mesh on a newly constructed symbol."""
    symbol = pybamm.Symbol("c")
    assert symbol.secondary_mesh is None


def test_BinaryOperator_from_json_secondary_mesh(tmp_path):
    """Only Patch 1 initializes secondary_mesh on a deserialized binary operator."""
    model = pybamm.BaseModel()
    variable = pybamm.Variable("x")
    model.rhs = {variable: pybamm.Addition(variable, 1)}
    model.initial_conditions = {variable: pybamm.Scalar(0)}
    pybamm.Discretisation().process_model(model)

    filename = str(tmp_path / "model")
    serialiser = Serialise()
    serialiser.save_model(model, filename=filename)
    restored = serialiser.load_model(filename + ".json")
    addition = next(
        node
        for node in restored.concatenated_rhs.pre_order()
        if isinstance(node, pybamm.Addition)
    )
    assert addition.secondary_mesh is None


def test_Symbol_create_copy_secondary_mesh():
    """Only Patch 1 initializes secondary_mesh on the symbol returned by create_copy."""
    original = pybamm.Symbol("c")
    copied = original.create_copy()
    assert copied.secondary_mesh is None
