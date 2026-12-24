import pybamm


def test_symbol__init__initializes_secondary_mesh():
    """Only Patch 1 initializes a new domain-bearing Symbol's secondary mesh."""
    symbol = pybamm.Symbol(
        "particle",
        domain=["negative particle"],
        auxiliary_domains={"secondary": "current collector"},
    )

    assert symbol.secondary_mesh is None


def test_binaryoperator__from_json_initializes_secondary_mesh(tmp_path):
    """Only Patch 1 gives a publicly reloaded Addition a secondary mesh slot."""
    model = pybamm.BaseModel()
    variable = pybamm.Variable("y")
    model.rhs = {variable: pybamm.Addition(variable, pybamm.Scalar(1))}
    model.initial_conditions = {variable: pybamm.Scalar(0)}
    pybamm.Discretisation().process_model(model)
    filename = str(tmp_path / "model")
    model.save_model(filename)

    restored = pybamm.load_model(filename + ".json")
    addition = restored.concatenated_rhs.children[0]

    assert addition.secondary_mesh is None


def test_symbol_create_copy_initializes_secondary_mesh():
    """Only Patch 1 initializes secondary_mesh on a copy with replacement children."""
    original = pybamm.Symbol("parent")
    child = pybamm.Symbol("replacement")

    copied = original.create_copy(new_children=[child])

    assert copied.secondary_mesh is None
