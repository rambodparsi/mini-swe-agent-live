# Patch comparison and test plan

The supplied diff changes a validation step in `BaseSolver.solve` for batch
inputs. Patch 1 rejects any overlap between the effective model input names and
names in concatenated initial conditions. Patch 2 rejects only when *all* input
names occur there. Thus a discretised ODE with an input `initial` in its initial
condition and a separate input `rate` in its RHS, solved for two dictionaries,
should raise the specified SolverError in Patch 1 but proceed in Patch 2.
Using an already discretised model isolates this difference from model setup.

Patch 1 additionally checks that concatenated initial conditions are not None;
Patch 2 does not. A fresh model with nonempty batch inputs could distinguish
this if the public solve path reaches the guard before constructing those
conditions. This is a candidate only: automatic discretisation may make this
case unreachable for supported model inputs. Simulation.solve builds the model
before delegating to BaseSolver.solve, so normally its concatenated initial
conditions are available and this extra guard is immaterial there.

Patch 2 also changes IDAKLU's empty-input array to have one row per effective
input dictionary. A model with no InputParameters solved using a batch of empty
dictionaries should therefore distinguish the patches in IDAKLU integration:
Patch 1 has only one input row while Patch 2 supplies the batch count. This is
independent of the partial-overlap validation difference. The same setup can be
sent through Simulation.solve, which delegates to BaseSolver.solve.

Changing the outer batch condition from len(inputs_list) to
len(model_inputs_list) matters only if input normalisation changes the list
length. No such documented input is identified yet; unused dictionary keys may
be filtered without changing the number of dictionaries.

ElectrodeSOHSolver._check_esoh_feasible is private, so tests must not call it.
Its normal public caller is ElectrodeSOHSolver.solve with one dictionary of
capacity inputs, as in the supplied example. Its internal algebraic feasibility
solve uses a single set of inputs rather than an IDAKLU batch. Neither changed
batch validation nor the IDAKLU change should affect this path. No supported
public input revealing a difference for this target is currently identified.

Tests will use public model construction, discretisation, solver and simulation
APIs only. Observed differential runs will determine the final assertions and
whether the candidate cases actually distinguish the patches.

## Observed results

`difftest /work/test_diff.py` confirmed both independent differences:

* `test_base_solver_solve_partial_initial_input_overlap` passes with Patch 1,
  observing SolverError with the initial-condition input message. Patch 2
  completes the solve instead, so the expected-exception test fails there.
* `test_simulation_solve_empty_input_batch` passes with Patch 2: two solutions
  are returned, each with state at t=1 agreeing with exp(-1) to relative
  tolerance 1e-3. Patch 1 raises ValueError: `inputs has wrong number of rows.
  Expected 2 but got 1`. Simulation builds the model and delegates to the base
  solver; the batch reaches IDAKLU because both patches skip initial-condition
  validation when the effective input-name set is empty.

A separate temporary differential probe called the public
ElectrodeSOHSolver.solve using the supplied Mohtat2020 capacity-input example.
It completed on the base version and both patches. This supports the analysis
that this target has no identified difference on its supported single-input
path; it is not retained as a differentiating test. The private feasibility
method is neither called nor inspected by tests. No additional test is claimed
for the None guard or the list-length guard because no independent supported
input demonstrating their effect has been established.
