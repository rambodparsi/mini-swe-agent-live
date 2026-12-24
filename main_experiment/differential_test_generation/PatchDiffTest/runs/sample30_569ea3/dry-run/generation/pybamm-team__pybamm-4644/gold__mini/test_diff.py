"""Behavioral differences in default mesh metadata on expression symbols."""

import pybamm
from pybamm.expression_tree.operations.serialise import Serialise


def test_Symbol_init_secondary_mesh_default():
    """Only Patch 2 gives a newly constructed symbol a secondary mesh default."""
    symbol = pybamm.Symbol("unmeshed")
    assert symbol.secondary_mesh is None


def test_Symbol_create_copy_secondary_mesh_default():
    """Only Patch 2 initializes secondary mesh metadata on a fresh symbol copy."""
    symbol = pybamm.Symbol("parent", domain=["negative electrode"])
    child = pybamm.Symbol("child", domain=["negative electrode"])
    copied = symbol.create_copy(new_children=[child])
    assert copied.secondary_mesh is None


def test_Serialise_load_model_and_load_model_BinaryOperator_from_json(tmp_path):
    """Only Patch 2 initializes secondary mesh metadata on loaded binary RHS nodes."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {state: pybamm.Addition(pybamm.Scalar(1), -state)}
    model.initial_conditions = {state: 0}
    pybamm.Discretisation().process_model(model)
    filename = str(tmp_path / "ode")
    Serialise().save_model(model, filename=filename)

    models = [
        Serialise().load_model(filename + ".json"),
        pybamm.load_model(filename + ".json"),
    ]
    for loaded in models:
        binary_rhs = loaded.concatenated_rhs.children[0]
        assert binary_rhs.secondary_mesh is None
