# Behavioral comparison

## BaseSolver.solve

The supplied patches change the multiple-input initial-condition guard. Let A
be the union of model-input names and I the names in the initial-condition tree.
Patch 1 rejects a nonempty A only when A is a subset of I. Patch 2 rejects when
A intersects I. Thus a batch with both an initial-condition input and a separate
RHS-only input is allowed past this guard by Patch 1 and rejected by Patch 2.
A batch with only IC inputs is rejected by both; a batch without IC inputs is
accepted by both, including input-free batches. Single-dictionary calls do not
enter either guard.

Patch 1 additionally bases its outer length check on model_inputs_list rather
than inputs_list. There is no demonstrated supported input here for which this
changes the batch length: model-input filtering changes dictionary keys, not
number of parameter sets.

Revealing input: a scalar ODE with initial value InputParameter('initial') and
RHS InputParameter('rate'), solved for two dictionaries containing both names.
Test via a concrete solver's inherited public solve method, asserting Patch 2's
SolverError. Keep the initial values identical so the test does not depend on
how Patch 1 handles different initial conditions in a batch.

## IDAKLUSolver integration

For nonempty batches, array([[]] * n) and empty((n, 0)) both construct float64
arrays of shape (n, 0) with no elements. They have no observable numerical
content difference. The empty-list case would produce different array shapes,
but is not a demonstrated supported solve request and is not used as a test.

## Simulation.solve

Without an experiment, Simulation.solve delegates the supplied input batch to
the solver's solve method after building the model. A small model with an input
in the initial condition and another input only in its evolution equation
therefore exposes the same rejection difference through this public entry
point. A separate test covers this wrapper's forwarding of the batch.

## ElectrodeSOHSolver._check_esoh_feasible

This is a private method, so tests may not call it directly. The supplied trace
shows its algebraic feasibility solve going through BaseSolver.solve. Its
normal feasibility calculation uses a single input mapping, not a user-provided
batch. ElectrodeSOHSolver.solve likewise accepts the electrode-capacity mapping
shown in the supplied example, not a batched BaseSolver input. The changed
multi-input guard is consequently inactive on this path, and the IDAKLU edit
does not affect AlgebraicSolver. No semantic difference is identified for this
target; no artificial private-method calls or replacement project code will be
used to force one.

## Observed validation

`difftest /work/test_diff.py` confirms both tests pass under Patch 2 and fail
under Patch 1 (and the base commit) with `DID NOT RAISE SolverError`. The direct
solver test explicitly discretises its model using the public Discretisation
interface. The simulation test instead exercises automatic building and batch
forwarding. No validity warnings were reported.
