# Patch comparison and test plan

## Behavioral differences

Both patches initialize `Symbol.mesh` to `None`. Only Patch 2 also initializes
`Symbol.secondary_mesh` to `None`. Thus a newly constructed Symbol has a readable
`secondary_mesh` under Patch 2, while Patch 1 ordinarily raises AttributeError.
This applies even when the symbol has an auxiliary domain: domain metadata alone
is not an assigned mesh.

Patch 1 also removes the domainless-variable `mesh = None` branch from
BaseModel.generic_deserialise. For ordinarily serialized symbols both patches
already supply this value in their constructors, so that branch removal should
not itself change the loaded value. Any difference in loaded models can instead
come from symbols that are reconstructed but do not receive a secondary mesh
assignment afterward (for example expression-tree nodes within equations).
The example-script edits in Patch 1 do not affect these library entry points.

## Targets and revealing inputs

1. **Symbol.__init__**: construct a Symbol with primary and secondary domains.
   Read its public `secondary_mesh`; Patch 2 supplies None and Patch 1 does not.
2. **Serialise.load_model**: save and load a small discretised ODE with an
   unsimplified binary RHS. Inspect the reconstructed binary expression through
   public model/expression properties. Its secondary-mesh initialization should
   distinguish the patches even though loading proceeds normally in both.
3. **BinaryOperator._from_json**: reach it indirectly using the preceding public
   serialization round trip, never calling the private method. An Addition
   expression reconstructs through Symbol.__init__ and inherits its difference.
4. **module-level load_model**: round-trip a discretised model through the public
   convenience loader, checking mesh initialization on the returned equation
   container rather than just an inner binary expression. This also exercises
   generic_deserialise without requiring private access.
5. **Symbol.create_copy**: copy a Symbol with replacement children using the documented
   `new_children` argument. The copy is made through its constructor: Patch 2
   gives it a None secondary mesh; Patch 1 leaves it absent.

All test expectations will be checked with runtime observations and difftest.
No project code will be replaced or inspected, and no private API will be used
by the tests. Tests for serialized binary expressions will also cover the
Serialise.load_model target, avoiding duplicate tests of that same expression.

## Runtime observations before writing tests

Running each patched package directly confirmed that a Symbol with primary and
secondary domains has no secondary_mesh under Patch 1 and has None under Patch 2.
The same was observed for a copied Symbol, and for both the NumpyConcatenation
RHS container and its Addition node after a small ODE serialization round trip.
Both public loaders completed successfully under both patches.

## Final difftest validation

All four tests pass with Patch 2 and fail with Patch 1. The failures are
AttributeError for secondary_mesh on, respectively, a fresh Symbol, a copied
Symbol with replacement children, a loaded Addition, and a loaded
NumpyConcatenation. The base version also fails all four. No validity warnings
were reported. The binary-node test covers both the public Serialise loader and
its indirect binary deserialization path; the convenience-loader test checks the
separate equation-container initialization path. No difference in ordinary
loaded domainless-variable primary meshes is asserted.
