# Patch comparison

## Symbol construction, copying and binary reconstruction
Both patches assign `mesh = None` after setting domains and before shape checks.
They differ only in whether the two bookkeeping assignments (`_print_name` and
`_saved_evaluates_on_edges`) precede that assignment. Ordinary supported Symbol
inputs do not expose a difference: the resulting name, children, domains and mesh
are identical. `create_copy` invokes construction again, and binary JSON
reconstruction invokes the same base constructor. No distinguishing test is
planned for these three targets; tests that merely check the mesh default would
pass under both patches. Artificial hooks into private initialization state are
not used.

## Model loading
`pybamm.load_model` delegates to `Serialise.load_model`; the latter reconstructs
symbols and delegates to the selected model class's `deserialise`. Both therefore
reach `BaseModel.generic_deserialise`.

Patch 1 explicitly clears the mesh of every domainless variable. Patch 2 leaves
its existing mesh untouched, relying on the Symbol constructor's default. For
ordinary freshly reconstructed symbols this has the same outcome. It differs
when a model deserializer initializes domainless-variable mesh metadata before
calling the public generic deserializer. The documented `battery_model` argument
allows selection of a model class, so a small BaseModel subclass can exercise
this case without replacing any project implementation.

Planned input: a saved discretised scalar ODE, with a saved mesh and a domainless
output variable. A model subclass's public deserialise method supplies an
existing submesh on that output before delegating to generic_deserialise. Assert
through loaded_model.variables that the mesh has been cleared (Patch 1), rather
than retained (Patch 2). Exercise both public loading entry points in one test.
The subclass only prepares deserialization inputs; it does not mock or replace
project code. Runtime differential testing will confirm the actual outcomes.

The unrelated example-script deletions in Patch 2 are not reached by any target.

## Observed differential results
The initial parameterized test exercised both entry points independently. Both
passed on Patch 1 and failed on Patch 2: the observed Patch 1 value was None;
the observed Patch 2 value was the supplied SubMesh0D instance. There were no
validity warnings. The final test uses only pybamm.load_model, whose delegation
also covers Serialise.load_model, avoiding duplicate tests of the same behavior.
