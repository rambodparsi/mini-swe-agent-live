import pybamm
from pybamm.expression_tree.operations.serialise import Serialise


def _save_ode(tmp_path):
    model = pybamm.BaseModel("mesh initialization roundtrip")
    state = pybamm.Variable("state")
    model.rhs = {state: pybamm.Addition(state, pybamm.Scalar(1))}
    model.initial_conditions = {state: 0}
    pybamm.Discretisation().process_model(model)
    path = tmp_path / "model"
    Serialise().save_model(model, filename=str(path))
    return str(path) + ".json"


def test_Symbol__init__secondary_domain_mesh():
    """Only Patch 2 initializes secondary_mesh before any discretisation."""
    symbol = pybamm.Symbol(
        "particle quantity",
        domain="negative particle",
        auxiliary_domains={"secondary": "negative electrode"},
    )
    assert symbol.secondary_mesh is None


def test_Symbol_create_copy_replacement_children_mesh():
    """Only Patch 2 supplies secondary_mesh on a copy with replacement children."""
    original = pybamm.Symbol("parent", children=[pybamm.Symbol("old")])
    copied = original.create_copy(new_children=[pybamm.Symbol("replacement")])
    assert copied.secondary_mesh is None


def test_Serialise_load_model_BinaryOperator_from_json_mesh(tmp_path):
    """Only Patch 2 initializes secondary_mesh on a reconstructed binary RHS node."""
    restored = Serialise().load_model(_save_ode(tmp_path))
    addition = next(
        node
        for node in restored.concatenated_rhs.pre_order()
        if isinstance(node, pybamm.Addition)
    )
    assert addition.secondary_mesh is None


def test_load_model_equation_container_mesh(tmp_path):
    """Only Patch 2 supplies secondary_mesh on the convenience loader's RHS container."""
    restored = pybamm.load_model(_save_ode(tmp_path))
    assert restored.concatenated_rhs.secondary_mesh is None
