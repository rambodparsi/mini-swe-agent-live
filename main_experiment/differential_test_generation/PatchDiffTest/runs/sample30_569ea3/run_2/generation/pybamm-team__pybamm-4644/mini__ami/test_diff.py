import pybamm


def test_symbol_init_secondary_mesh():
    """Only Patch 1 initializes a domain-bearing Symbol's secondary mesh."""
    symbol = pybamm.Symbol(
        "concentration",
        domains={"primary": ["negative electrode"], "secondary": ["current collector"]},
    )
    assert symbol.secondary_mesh is None


def test_binaryoperator_from_json_secondary_mesh(tmp_path):
    """Only Patch 1 initializes secondary_mesh on a deserialized Addition."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {state: pybamm.InputParameter("source") + state}
    model.initial_conditions = {state: pybamm.Scalar(0)}
    pybamm.Discretisation().process_model(model)
    filename = str(tmp_path / "ode")
    model.save_model(filename=filename)
    loaded = pybamm.load_model(filename + ".json")
    addition = next(
        node for node in loaded.concatenated_rhs.pre_order()
        if isinstance(node, pybamm.Addition)
    )
    assert addition.secondary_mesh is None


def test_symbol_create_copy_secondary_mesh():
    """Only Patch 1 initializes secondary_mesh on a copy with replacement children."""
    symbol = pybamm.Symbol("parent", children=[pybamm.Symbol("original")])
    copied = symbol.create_copy(new_children=[pybamm.Symbol("replacement")])
    assert copied.secondary_mesh is None
