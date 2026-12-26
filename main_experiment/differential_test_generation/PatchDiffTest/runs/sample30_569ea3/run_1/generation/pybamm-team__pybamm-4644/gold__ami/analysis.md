# Patch comparison and test plan

Patch 1 assigns `Symbol.mesh = None` after initializing the saved-edge cache and
print name. Patch 2 assigns the same value just before those two initializations.
For ordinary supported Symbol inputs the resulting public state is identical;
the other two initializations do not consume or modify mesh.

Consequently direct Symbol construction, BinaryOperator JSON reconstruction
(which invokes Symbol initialization), and Symbol.create_copy (which constructs
a fresh symbol) have no apparent distinguishing behavior. Merely checking the
presence or value of mesh cannot distinguish the patches.

Patch 2 also removes an explicit `mesh = None` for domainless variables in
BaseModel.generic_deserialise. Both Serialise.load_model and the public
pybamm.load_model wrapper reach this path. This can differ only if a domainless
variable already has a non-None mesh when reconstructed. Ordinary scalar and
binary expression reconstructions initialize mesh to None in both patches, so
standard scalar-output round trips should agree. Spatial outputs still take the
same nonempty-domain branch in both patches.

Investigate whether a supported structured expression (particularly a domain
concatenation, which takes a full mesh) can reconstruct with a non-None mesh and
empty domain. A saved model with such an output would expose the difference in
both model-loading entry points. If no supported reconstruction produces that
state, report no difference for those entry points as well. Arbitrary changes to
project constructors or private-state assertions are not valid differentiators.

The example-script removal in Patch 2 is not on any requested call path.

## Observations and conclusion

Public-interface runtime probes showed that a DomainConcatenation has no mesh
attribute before either patch, even when supplied a full mesh. Clearing its
domains and saving/loading it did not provide a pre-existing mesh to preserve.
It therefore did not expose the removed assignment.

Ran `difftest /work/test_diff.py` with four exploratory checks (now retained in
`exploratory_checks.py`):

| Check | Base | Patch 1 | Patch 2 |
| --- | --- | --- | --- |
| Symbol initialization, spatial domain | AttributeError for mesh | pass | pass |
| Symbol.create_copy after assigning an original mesh | AttributeError for mesh | pass | pass |
| Serialise.load_model, domainless Addition output | pass | pass | pass |
| pybamm.load_model, scalar and spatial outputs | pass | pass | pass |

The reconstructed Addition check indirectly exercises BinaryOperator._from_json
without calling a private method. Its public mesh value is None in both patches.
The scalar output loads with mesh None, and the spatial output receives a mesh
with three points, in both patches.

The removal in generic_deserialise is a conditional behavioral difference for
an already-constructed domainless variable with a non-None mesh. No supported
saved-model input was found that reconstructs that state along the requested
loading paths. Directly supplying such a variable to generic_deserialise would
not test either requested load_model entry point. No project code was replaced
and no source files or private state were inspected in these probes.

No distinguishing tests were found. The final test_diff.py intentionally has no
tests rather than presenting common-behavior checks as differentiators. This is
a conclusion for the requested interfaces and supported inputs investigated,
not a claim that the two entire patches are textually or universally equivalent.
