"""Behavioral differences in Symbol initialization and mesh handling.

Patch 1 assigns mesh before initializing the two caches and preserves a mesh
already attached to a domainless symbol during model deserialization.
Patch 2 initializes the caches first and clears that mesh on deserialization.
"""

import pytest
import pybamm


@pytest.mark.parametrize("attribute", ["_saved_evaluates_on_edges", "_print_name"])
def test_symbol_mesh_setter_runs_before_cache_initialization(attribute):
    """A subclass property can observe Symbol.__init__'s assignment order."""
    class MeshAwareSymbol(pybamm.Symbol):
        def _evaluate_for_shape(self):
            return 0

        @property
        def mesh(self):
            return self._mesh

        @mesh.setter
        def mesh(self, value):
            self.cache_present_when_mesh_was_set = attribute in self.__dict__
            self._mesh = value

    symbol = MeshAwareSymbol("mesh-aware")
    assert symbol.mesh is None
    assert attribute in symbol.__dict__
    # Patch 1: False; Patch 2: True, because mesh is assigned after the caches.
    assert symbol.cache_present_when_mesh_was_set is False


@pytest.mark.parametrize("explicit_domains", [False, True])
def test_initialized_domainless_symbol_retains_assigned_mesh(explicit_domains):
    """Initialization supplies the default; deserialization need not reset it."""
    kwargs = {"domains": {"primary": []}} if explicit_domains else {}
    symbol = pybamm.Symbol("domainless output", **kwargs)
    assert symbol.mesh is None
    assert symbol.domain == []
    attached_mesh = object()
    symbol.mesh = attached_mesh

    properties = {
        "concatenated_rhs": pybamm.Scalar(0),
        "concatenated_algebraic": pybamm.Scalar(0),
        "concatenated_initial_conditions": pybamm.Scalar(0),
        "bounds": ([], []),
        "events": [],
        "mass_matrix": None,
        "mass_matrix_inv": None,
        "variables": {"output": symbol},
        "mesh": {},
        "geometry": None,
    }
    model = pybamm.BaseModel.generic_deserialise(pybamm.BaseModel(), properties)
    assert model.is_discretised is True
    assert model.variables["output"] is symbol
    assert symbol.secondary_mesh is None
    # Patch 1 retains the assigned object; Patch 2 explicitly replaces it with None.
    assert symbol.mesh is attached_mesh
