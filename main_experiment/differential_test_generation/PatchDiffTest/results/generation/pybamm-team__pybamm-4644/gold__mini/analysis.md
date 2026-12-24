# Patch behavior and test plan

The supplied patches differ in Symbol.__init__: both initialize the public
`mesh` attribute to None, but only Patch 2 initializes `secondary_mesh` to None.
Patch 1 leaves secondary_mesh absent unless a later processing stage assigns it.
The example-script cleanup in Patch 1 does not affect these library entry points.

1. Symbol.__init__: constructing a plain Symbol with no spatial domain reveals
   the difference by reading secondary_mesh (None in Patch 2, absent in Patch 1).
2. Symbol.create_copy: creates a new Symbol through its constructor. Copy a symbol
   with a spatial domain and replacement children; the new symbol gets the
   secondary_mesh default only with Patch 2. This is initialization, not retention
   of the original symbol's discretisation metadata.
3. BinaryOperator._from_json: invokes Symbol.__init__, so a reconstructed binary
   expression has secondary_mesh only with Patch 2. Exercise it indirectly by
   saving and loading a discretised ODE with an Addition on its RHS. Inspect the
   reconstructed binary expression through the model's public expression tree.
4. Serialise.load_model: reconstructs the expression tree and then calls model
   deserialisation. Loading without saved plotting variables leaves the RHS
   expressions with their constructor metadata; it exposes the difference above.
5. base_model.load_model: the public pybamm.load_model wrapper delegates to the
   same loader and exhibits the same expression metadata difference. One shared
   loading test will exercise both entry points and binary reconstruction.

Patch 1 also removes the assignment of None to mesh for domainless variables in
BaseModel.generic_deserialise. For ordinarily serialised symbols both patches
already initialize mesh to None, so this removal has no additional observable
value difference for these inputs. Domainful variables continue to receive mesh
assignments, and the secondary-mesh assignments in generic_deserialise are
unchanged. Testing only loaded plotting variables could therefore hide the
constructor difference; the planned test inspects a loaded RHS expression.

All tests use public constructors, copying, serialization, loaders, and public
expression metadata. No private deserialisation method is called directly.

## Observed results

`difftest /work/test_diff.py` reports all three tests passing on Patch 2 and
raising AttributeError on Patch 1 (also on the base version). The loaded binary
node is a Subtraction after discretisation simplifies the original Addition;
its reconstruction still uses the inherited BinaryOperator._from_json path.
The shared loading test constructs models through both loaders and checks each
model's reconstructed binary RHS. No validity warnings were reported.
