import pybamm


def test_symbol_init_secondary_domain_has_unassigned_mesh():
    """Only Patch 2 supplies an unassigned secondary mesh on a new Symbol."""
    symbol = pybamm.Symbol(
        "concentration",
        domain="negative particle",
        auxiliary_domains={"secondary": "negative electrode"},
    )
    assert symbol.secondary_mesh is None


def test_symbol_create_copy_with_new_children_initializes_secondary_mesh():
    """Only Patch 2 initializes secondary mesh when copying with new children."""
    symbol = pybamm.Symbol("parent", children=[pybamm.Symbol("old")])
    replacement = pybamm.Symbol("replacement")
    copied = symbol.create_copy(new_children=[replacement])
    assert copied.children == [replacement]
    assert copied.domains == symbol.domains
    assert copied.mesh is None
    assert copied.secondary_mesh is None


def test_load_model_serialise_load_model_binaryoperator_from_json_secondary_mesh(tmp_path):
    """Only Patch 2 initializes secondary meshes on JSON-rebuilt RHS additions."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {state: state + 2}
    model.initial_conditions = {state: 1}
    pybamm.Discretisation().process_model(model)
    filename = str(tmp_path / "scalar_model")
    model.save_model(filename=filename)

    restored = pybamm.load_model(filename + ".json")
    additions = [
        node
        for node in restored.concatenated_rhs.pre_order()
        if isinstance(node, pybamm.Addition)
    ]
    assert len(additions) == 1
    assert additions[0].secondary_mesh is None
