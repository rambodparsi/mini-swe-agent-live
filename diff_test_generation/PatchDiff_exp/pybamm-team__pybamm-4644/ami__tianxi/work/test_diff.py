"""Regression tests for Symbol mesh initialization and its downstream use.

These assertions describe Patch 1's behavior. Patch 2 initializes mesh later
and explicitly clears an existing domainless variable's mesh on deserialization.
"""

import pytest
import pybamm


@pytest.mark.parametrize("domain", [None, [], "negative electrode"])
def test_symbol_mesh_is_initialized_before_caches(domain, monkeypatch):
    """A subclass's mesh setter observes the constructor's assignment order."""
    monkeypatch.setattr(pybamm.settings, "debug_mode", False)

    class ObservedSymbol(pybamm.Symbol):
        @property
        def mesh(self):
            return self._mesh

        @mesh.setter
        def mesh(self, value):
            self.cache_state_at_mesh_assignment = (
                hasattr(self, "_saved_evaluates_on_edges"),
                hasattr(self, "_print_name"),
            )
            self._mesh = value

    symbol = ObservedSymbol("observed", domain=domain)
    assert symbol.mesh is None
    assert symbol.cache_state_at_mesh_assignment == (False, False)
    assert symbol._saved_evaluates_on_edges == {}
    assert symbol._print_name is None


@pytest.mark.parametrize("domain", [None, []])
def test_domainless_symbol_mesh_survives_model_deserialization(domain):
    """Patch 1 relies on constructor defaults instead of resetting mesh.

    Once a caller attaches a mesh, that distinction becomes observable even
    though both patches supplied the same initial None value in Symbol.__init__.
    """
    symbol = pybamm.Symbol("domainless output", domain=domain)
    assert symbol.mesh is None
    existing_mesh = object()
    symbol.mesh = existing_mesh
    properties = {
        "concatenated_rhs": pybamm.Scalar(0),
        "concatenated_algebraic": pybamm.Scalar(0),
        "concatenated_initial_conditions": pybamm.Scalar(0),
        "bounds": None,
        "events": [],
        "mass_matrix": None,
        "mass_matrix_inv": None,
        "variables": {"output": symbol},
        "mesh": {},
        "geometry": {},
    }
    model = pybamm.BaseModel.generic_deserialise(pybamm.BaseModel(), properties)
    assert model.variables["output"] is symbol
    assert symbol.mesh is existing_mesh
    assert symbol.secondary_mesh is None
    assert model.is_discretised is True
