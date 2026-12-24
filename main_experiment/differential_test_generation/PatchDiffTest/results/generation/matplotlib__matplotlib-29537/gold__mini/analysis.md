# Behavioral analysis

The patches differ only for NumPy boolean scalars (`numpy.bool_`). Patch 1
recognizes these as boolean mode selectors; Patch 2 treats them as explicit
numeric offsets. Python booleans and ordinary numeric offsets do not distinguish
the patches.

Public entry points and distinguishing inputs:

1. `ScalarFormatter.set_useOffset`: calling the setter with `np.bool_(True)`
   selects automatic offset calculation in Patch 1, but disables it and stores
   a forced offset of one in Patch 2. `get_useOffset()` exposes the mode.
2. `_AxesBase.ticklabel_format`: this public Axes method forwards `useOffset`
   to the selected major formatter. With `np.bool_(True)` and fixed ticks from
   100000 to 100008, Patch 1 automatically subtracts the common large offset;
   Patch 2 subtracts one. Drawing the figure and reading public tick labels
   reveals the difference in actual displayed values.
3. `ScalarFormatter.__init__`: an explicit `useOffset=np.bool_(True)` reaches
   the setter without conversion. Before any automatic calculation, Patch 1
   initializes the public `offset` to zero, while Patch 2 stores the NumPy true
   value (numerically one). This distinguishes initial numeric state rather
   than the setter mode or final tick labels.

The tests use only public constructors, methods, and the documented/public
`offset` attribute (also used by the supplied repository test). No project
code is replaced or inspected. Expected outcomes will be checked with difftest.

## Observed validation

`difftest /work/test_diff.py` reported all three tests passing on the base
revision and Patch 1, and failing on Patch 2, with no validity warnings.
Patch 2 returned false for automatic mode, displayed `99999` instead of `0`
for the first tick, and initialized `offset` to `np.True_` instead of zero.
