# Behavioral analysis

Both patches initialize Symbol.mesh to None after assigning domains. Patch 2 does
so before initializing the internal edge-evaluation cache and print name, while
Patch 1 does so immediately afterwards. With ordinary documented constructor
inputs there is no intervening call to user code, so this ordering has no
observable difference. The same applies to Symbol.create_copy and the
BinaryOperator JSON reconstruction path; both eventually execute this same
initialization. No distinguishing tests are planned for those three targets.

The substantive difference is BaseModel.generic_deserialise: Patch 1 explicitly
sets every domainless output variable's mesh to None; Patch 2 leaves its mesh
unchanged. Freshly reconstructed built-in symbols already have mesh=None in both
patches, so ordinary built-in model round trips should agree. A custom model's
public deserialise hook can, however, supply a mesh-bearing domainless output
before delegating to generic_deserialise. This is relevant for custom model
extensions that provide their own output metadata. Patch 1 discards this mesh;
Patch 2 preserves it.

The proposed distinguishing input is a discretised custom BaseModel, saved using
Serialise.save_model with output variables, then loaded using the documented
battery_model override. Its public deserialise hook attaches a mesh to one
reconstructed domainless output and delegates to generic_deserialise. Both
Serialise.load_model and the public pybamm.load_model wrapper reach this hook.
The test will check the output variable's public mesh attribute through both
loaders. No library implementation will be patched, and no private attributes or
private JSON reconstruction methods will be accessed.

Patch 2's example-script deletion does not affect any of the requested targets.

## Observations

The distinguishing test was run with difftest. Patch 2 restored the probe mesh
with three points through both public loaders. Patch 1 cleared it to None. The
final test gathers results from both loaders before checking mesh presence, so
both requested loading entry points execute even on the failing patch. The
subclass is a new model extension passed through the documented battery_model
argument, not a replacement of any PyBaMM class or method.
