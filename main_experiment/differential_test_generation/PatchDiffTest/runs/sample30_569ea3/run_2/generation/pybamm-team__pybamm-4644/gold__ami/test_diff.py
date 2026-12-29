import pybamm

from pybamm.expression_tree.operations.serialise import Serialise


class MeshInitialisingModel(pybamm.BaseModel):
    """A model deserializer that supplies mesh metadata before generic loading."""

    @classmethod
    def deserialise(cls, properties):
        properties["variables"]["constant"].mesh = properties["mesh"][
            "current collector"
        ]
        return cls.generic_deserialise(cls(), properties)


def test_load_model_clears_preinitialised_domainless_mesh(tmp_path):
    """Check whether generic loading clears an existing domainless-variable mesh."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("state")
    model.rhs = {state: -state}
    model.initial_conditions = {state: 1}
    model.variables = {"constant": pybamm.Scalar(2)}
    mesh = pybamm.Mesh(
        {"current collector": {pybamm.standard_spatial_vars.z: {"position": 1}}},
        {"current collector": pybamm.SubMesh0D},
        {},
    )
    pybamm.Discretisation(mesh, {}).process_model(model)
    filename = str(tmp_path / "model")
    Serialise().save_model(
        model, mesh=mesh, variables=model.variables, filename=filename
    )
    loaded = pybamm.load_model(
        filename + ".json", battery_model=MeshInitialisingModel
    )
    assert loaded.variables["constant"].mesh is None
