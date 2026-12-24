# Patch comparison and planned tests

Patch 1 sets both public attributes `mesh` and `secondary_mesh` to `None`
after domain initialization. Patch 2 sets only `mesh` to `None`, after the
cache and print-name initializations. For ordinary supported construction,
the meaningful difference is therefore whether `secondary_mesh` exists.
Both patches give `mesh` the same value; a test of that attribute alone
would not distinguish them. No custom subclasses or overridden setters
are needed to expose the difference.

## Target relationships and revealing inputs

1. **Symbol.__init__**: construct an ordinary `pybamm.Symbol` with a primary
   domain and a secondary auxiliary domain, as supported by the supplied
   repository test. Read the public `secondary_mesh`: Patch 1 initializes
   it to None, whereas Patch 2 leaves it absent.
2. **BinaryOperator._from_json**: do not call this private method directly.
   Build a small domain-free ODE with an Addition as its right-hand side,
   discretise it, save it using `BaseModel.save_model`, and reload it using
   `pybamm.load_model`. The supplied trace establishes that binary-operator
   deserialization calls Symbol.__init__. The reconstructed Addition's
   public `secondary_mesh` should therefore distinguish the patches.
   Temporary files and an explicit filename avoid clock-dependent names.
3. **Symbol.create_copy**: copy an ordinary Symbol, supplying replacement
   children through its documented argument. The supplied implementation
   constructs a fresh Symbol with the existing domains. Check the returned
   copy's public `secondary_mesh`, not the original object's state.

Each test exercises a separate requested entry point. They necessarily
observe the same added attribute because that is the only ordinary
behavioral difference in the patches. All checks will be validated with
difftest, and the JSON round-trip route will first be exercised to confirm
that it returns a binary operator through the public interface.

## Observed validation

`difftest /work/test_diff.py` confirmed that all three tests pass under
Patch 1 and raise AttributeError under Patch 2 (and the base revision).
For the JSON round trip, the observed reconstructed node is an Addition;
the loaded model exposes it as `concatenated_rhs.children[0]` rather than
through `rhs`, which is empty on the loaded model. No private API calls,
project modifications, or source inspection are used by the tests.
