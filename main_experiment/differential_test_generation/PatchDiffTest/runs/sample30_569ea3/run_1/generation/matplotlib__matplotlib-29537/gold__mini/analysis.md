# Behavioral differences

Patch 1 recognizes both Python booleans and NumPy boolean scalars as offset-mode switches. Patch 2 recognizes only Python booleans, so a NumPy boolean instead becomes a forced numeric offset. Ordinary Python booleans and numeric inputs are not distinguished by these patches.

The public `get_useOffset()` method exposes the automatic-mode difference for `np.bool_(True)`. Public tick formatting can also distinguish automatic offset selection from a forced offset of one.

## Target coverage and revealing inputs

- `ScalarFormatter.set_useOffset`: start with a forced numeric offset, then pass `np.bool_(True)`. Check `get_useOffset()` to distinguish enabling automatic mode from forcing an offset.
- `_AxesBase.ticklabel_format`: pass `useOffset=np.bool_(True)` on the x axis with small, widely spaced ticks. This wrapper forwards the value to the formatter. Automatic mode should select no offset, whereas forced mode retains an offset of one; compare public formatted tick labels.
- `ScalarFormatter.__init__`: supply `useOffset=np.bool_(True)` and attach the formatter to an axis with closely spaced ticks around 100000. The constructor forwards this argument to the setter. Automatic mode can select the large common offset, while forced mode retains one; compare the public offset annotation.

These cover mode selection, small-value tick formatting through the axes wrapper, and large-value automatic offset selection through constructor configuration. Exact expected outputs will be checked with difftest before submission.

## Observed validation

`difftest /work/test_diff.py` confirmed all three tests pass under Patch 1 and fail under Patch 2, with no validity warnings:

- Setter: `get_useOffset()` is true under Patch 1 and false under Patch 2.
- Axes wrapper: tick labels are `['0', '2', '4']` under Patch 1 and `['−1', '1', '3']` under Patch 2.
- Constructor: the offset annotation is `+1e5` under Patch 1 and `+1` under Patch 2.

The base version passes all three tests as well. Tests use only public APIs and do not inspect or replace project code.
