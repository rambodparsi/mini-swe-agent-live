# Behavioral comparison

Patch 1 initializes both public attributes `mesh` and `secondary_mesh` to
`None` in `Symbol.__init__`. Patch 2 initializes only `mesh`. On ordinary
symbols, accessing `secondary_mesh` therefore returns `None` with Patch 1
but raises `AttributeError` with Patch 2. Neither patch is assumed correct.
Both initialize `mesh` before shape testing; the small ordering difference
relative to the internal cache initialization does not suggest another
observable difference for the supported inputs used here.

## Targets and revealing inputs

1. `Symbol.__init__`: construct a plain `pybamm.Symbol("c")` and read its
   public `secondary_mesh` attribute. This directly exposes the missing
   initialization without requiring discretization.
2. `BinaryOperator._from_json`: avoid directly calling this private method.
   Instead save and load a discretized scalar ODE through public
   `Serialise.save_model` / `load_model`. Use an addition in its RHS, locate
   the reconstructed `Addition` through the public expression-tree traversal,
   and read its `secondary_mesh`. Binary-operator deserialization invokes
   `Symbol.__init__`, so Patch 1 should initialize the reconstructed node's
   attribute while Patch 2 should leave it absent.
3. `Symbol.create_copy`: copy a plain symbol using its public `create_copy`
   method and inspect the new object's `secondary_mesh`. This method constructs
   another symbol, so the same initialization difference is observable on the
   returned copy rather than only on the original object.

Each target gets one test. Assertions will be checked with `difftest`; no
private method, private attribute, monkeypatching, or source inspection is
needed. The round-trip uses a temporary directory and an explicit filename.

## Observed validation

`difftest /work/test_diff.py` confirmed all three tests pass under Patch 1.
Under Patch 2, each fails with `AttributeError` for `secondary_mesh`: on a
`Symbol` for direct construction and copying, and on an `Addition` for the
public serialization round-trip. The base commit has the same failures as
Patch 2. No validity warnings were reported.
