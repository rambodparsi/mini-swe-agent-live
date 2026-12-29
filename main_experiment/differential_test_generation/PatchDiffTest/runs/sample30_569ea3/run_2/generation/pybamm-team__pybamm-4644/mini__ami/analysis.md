# Patch comparison and test plan

Patch 1 assigns both public attributes `mesh = None` and
`secondary_mesh = None` in Symbol construction. Patch 2 assigns only
`mesh = None`. Thus a fresh Symbol has a readable, unset secondary mesh
under Patch 1, but accessing that attribute raises AttributeError under
Patch 2. Both patches initialize mesh before shape testing; their different
placement relative to the two internal bookkeeping assignments does not
suggest another observable difference for ordinary supported inputs.

## Targets and revealing inputs

1. **Symbol::__init__**: construct a named Symbol with primary and secondary
   domains. Reading its public `secondary_mesh` distinguishes the patches.
2. **BinaryOperator::_from_json**: the provided call trace establishes that
   deserializing a binary operator invokes Symbol initialization. To avoid
   calling a private method, save and reload a small discretized ODE through
   the public model serialization API, and inspect an Addition in the loaded
   right-hand-side expression. Its `secondary_mesh` should expose the same
   difference. This plan must be checked experimentally because the public
   loader could subsequently set that attribute.
3. **Symbol::create_copy**: copying an ordinary named Symbol invokes its class
   constructor with its domains and children. Use replacement children to
   exercise the copying API, then read the copy's `secondary_mesh`. Patch 1
   initializes it and Patch 2 does not.

Each target gets one test. Tests use only public attributes and public calls;
the private deserializer is reached indirectly through model loading. No
project source inspection or replacement is needed. The assertions will be
validated with difftest before submission.

## Observed validation

`difftest /work/test_diff.py` ran all three tests against the base commit and
both patches. Every test passed under Patch 1. Under Patch 2, each raised
AttributeError when reading `secondary_mesh` (on Symbol for construction and
copying, and on Addition for the model round-trip). The base commit had the
same AttributeErrors. No validity warnings were reported. In particular,
the public model loader does not subsequently initialize the loaded
Addition's secondary mesh, so the indirect deserialization test reveals
the constructor difference as planned.
