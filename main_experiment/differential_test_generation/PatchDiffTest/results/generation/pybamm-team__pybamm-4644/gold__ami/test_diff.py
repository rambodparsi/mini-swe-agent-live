"""Public loading APIs and custom model output-mesh metadata."""

import pybamm
from pybamm.expression_tree.operations.serialise import Serialise


class MeshAwareModel(pybamm.BaseModel):
    """Model extension that restores mesh metadata for a global probe output."""

    @classmethod
    def deserialise(cls, properties):
        # A global probe has no symbolic domain, but its custom processing uses
        # the model's sampling mesh. Restore that metadata before generic setup.
        properties["variables"]["probe"].mesh = properties["mesh"]["wire"]
        return cls.generic_deserialise(cls(), properties)


def test_Serialise_load_model_and_load_model_keep_custom_probe_mesh(tmp_path):
    """Patch 2 preserves a custom domainless output mesh; Patch 1 clears it."""
    model = pybamm.BaseModel()
    state = pybamm.Variable("probe")
    model.rhs = {state: -state}
    model.initial_conditions = {state: 1}
    model.variables = {"probe": state}
    pybamm.Discretisation().process_model(model)

    x = pybamm.SpatialVariable("x", domain=["wire"])
    mesh = pybamm.Mesh(
        {"wire": {x: {"min": 0, "max": 1}}},
        {"wire": pybamm.Uniform1DSubMesh},
        {x: 3},
    )
    filename = str(tmp_path / "probe_model")
    Serialise().save_model(model, mesh=mesh, variables=model.variables, filename=filename)

    restored_meshes = []
    for load_model in (Serialise().load_model, pybamm.load_model):
        restored = load_model(filename + ".json", battery_model=MeshAwareModel)
        restored_meshes.append(restored.variables["probe"].mesh)
    assert all(mesh is not None for mesh in restored_meshes)
