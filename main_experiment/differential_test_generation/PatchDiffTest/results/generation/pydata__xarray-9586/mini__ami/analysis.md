# Patch comparison and test plan

The supplied patches differ in two branches of `preprocess_scalar_types`:

* For Python str/bytes scalars, Patch 1 passes a zero-dimensional NumPy array,
  preserving the scalar's width, whereas Patch 2 passes the scalar's type,
  discarding width information before promotion.
* For explicit NumPy Unicode/byte-string dtype objects, Patch 1 leaves the dtype
  unchanged, whereas Patch 2 replaces it with the corresponding unsized scalar
  type. Other input categories are unchanged by the supplied edits.

## Target relationships and revealing inputs

1. `dtypes.result_type` directly performs promotion using the preprocessed
   arguments. Compare a short string array with a longer Python string scalar
   (and equivalently bytes), and compare explicit fixed-width string dtypes.
   The resulting dtype width should expose each changed branch independently.
2. `utils.maybe_coerce_to_str` calls `dtypes.result_type` while deciding how to
   convert a pandas string index back into an array. Use original coordinate
   arrays of different fixed-width Unicode dtypes and an appended pandas index.
   Runtime probes will establish whether the promotion inputs retain arrays or
   become dtype objects and whether any width loss survives conversion.
3. `duck_array_ops.where` promotes its two value inputs using `as_shared_dtype`,
   which calls `dtypes.result_type`. A short fixed-width string array and a
   longer Python scalar, with a condition selecting the scalar at least once,
   can expose scalar truncation and/or a differing output dtype. Also probe two
   fixed-width arrays to check whether promotion loses their explicit widths.

Tests will only call the named public functions and inspect returned values and
public dtype information. Initial probes establish actual outcomes before any
value assertions are written.

## Observed results and final coverage

`difftest` diagnostic runs confirmed:

* `result_type(array(['a']), 'longer')`: Patch 1 returns U6; Patch 2
  returns U1. The analogous bytes case returned S6 versus S1.
* `result_type(dtype('U3'), dtype('U9'))`: Patch 1 returns U9; Patch 2
  returns unsized U. This tests the independent dtype-object branch.
* `where([True, False], array(['a', 'b']), 'longer')`: Patch 1 returns
  `['a', 'longer']` with dtype U6; Patch 2 returns `['a', 'l']` with dtype
  U1. The final test checks the observable selected values, rather than
  repeating the promotion-dtype assertion of the direct result_type test.
* `where` with two string arrays behaved identically under both patches.

No distinguishing test was found for `maybe_coerce_to_str`. Both patches
returned U6 for coordinates containing 'a' and 'longer', and U2 for padded
U12/U15 coordinates containing 'a' and 'bc'. Further probes using empty
Unicode arrays, padded bytes arrays, mixed Unicode/bytes, mixed Unicode/numeric,
and object/string arrays also agreed. The relevant differences affect string
width, not the string-versus-object promotion category. This coercion's observed
output width is inferred from index contents, not retained from the original
coordinate widths, so the differing promoted widths do not manifest in its
output. It is therefore reported with no distinguishing tests rather than
including a test that passes both patches.

The final file contains two independent result_type tests (scalar input and
explicit dtype input) and one where test (selected scalar data preservation).
All expected values were observed in the diagnostic runs before assertions
were written. No repository source or private interfaces were inspected.
