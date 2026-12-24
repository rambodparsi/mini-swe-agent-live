# Behavioral analysis

The supplied patches differ only in recognizing NumPy Boolean scalars. Patch 1
recognizes Python bool values; Patch 2 additionally recognizes numpy.bool_.
Python booleans and ordinary numeric offsets take the same paths in both patches.

For a NumPy true scalar, Patch 1 treats the value as a fixed numeric offset
(equal to 1) and disables automatic offset selection. Patch 2 treats it as an
automatic-offset flag, resetting the current offset to zero and enabling
subsequent automatic offset selection. NumPy false also differs in classification,
although its numerical value is zero and many visible results therefore coincide.

Target-specific checks, to be confirmed by executing the patched versions:

1. ScalarFormatter.set_useOffset: start with a fixed numeric offset and call
   set_useOffset(numpy.bool_(True)). get_useOffset() should expose disabled
   automatic mode in Patch 1 and enabled mode in Patch 2.
2. Axes.ticklabel_format: use a linear x axis with fixed tick positions close to
   100000, and pass useOffset=numpy.bool_(True), axis='x'. This method forwards
   the value to the major formatter. Public tick labels after drawing should
   distinguish a fixed offset of 1 from automatic subtraction of 100000.
3. ScalarFormatter.__init__: explicitly pass useOffset=numpy.bool_(True).
   Construction forwards this argument to set_useOffset. Its public offset
   attribute should initially be a fixed true-valued numeric offset in Patch 1,
   but zero in Patch 2, before tick locations have been supplied.

Only public constructors, methods, and attributes will be used. No project code
will be inspected or replaced. Tests will assert observed Patch 2 behavior;
this choice does not presume that Patch 2 is correct.

## Execution observations

A diagnostic run with difftest confirmed the predicted public results:

| Observation | Patch 1 | Patch 2 |
| --- | --- | --- |
| get_useOffset() after setting NumPy true | False | numpy.True_ |
| x tick labels after ticklabel_format | 99999, 100001, 100003, 100005, 100007 | 0, 2, 4, 6, 8 |
| initial offset after explicit NumPy true construction | numpy.True_ | 0 |

The final tests independently exercise mode selection through the setter,
visible label formatting through the axes method, and initial offset state
through the constructor. Each asserts a value observed in Patch 2.
