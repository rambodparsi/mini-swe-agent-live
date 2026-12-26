# Patch behavior analysis

The supplied patches differ only in the type check in ScalarFormatter.set_useOffset:
Patch 1 recognizes Python bool; Patch 2 also recognizes numpy.bool_. For ordinary
Python booleans and numeric offsets the branch choice is unchanged.

For numpy.bool_(True), Patch 1 treats the value as a forced numeric offset and
turns automatic offset selection off. Patch 2 treats it as a boolean switch,
clears the forced offset, and enables automatic offset selection. For
numpy.bool_(False), the same branch difference exists, though both disable
automatic offset selection and produce a zero-valued offset. Tests will focus
on the visibly different True case rather than implementation-specific types.

Public call paths and revealing inputs:

1. ScalarFormatter.set_useOffset: start with a forced numeric offset, then call
   set_useOffset(numpy.bool_(True)). The public get_useOffset() reports whether
   automatic selection was enabled.
2. Axes.ticklabel_format: use a linear x-axis with ticks around 100000, then pass
   useOffset=numpy.bool_(True), axis='x'. This delegates to the formatter setter.
   Public tick formatting should reveal automatic offset 100000 in Patch 2,
   rather than the forced offset 1 in Patch 1.
3. ScalarFormatter constructor: explicitly pass useOffset=numpy.bool_(True).
   Initialization delegates to the same setter. Its public offset value should
   start at zero in Patch 2 and at the supplied True value in Patch 1.

Each target gets one test, exercising a distinct public entry point and
observable result. Probes will establish actual outcomes before assertions
are written; tests will not inspect source or private state.

## Observed results

The probe run via difftest confirmed that Patch 1 reports False from
get_useOffset(), formats the ticks as 99999, 100001, 100003, 100005, 100007,
and initializes offset to numpy True. Patch 2 reports numpy True, formats
those ticks as 0, 2, 4, 6, 8, and initializes offset to integer zero.
The final assertions use these observed Patch 2 results. The baseline
agrees with Patch 2 on these inputs.
