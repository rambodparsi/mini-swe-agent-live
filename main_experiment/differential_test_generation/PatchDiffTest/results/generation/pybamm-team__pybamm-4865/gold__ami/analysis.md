# Behavioral analysis

## Patch differences

1. In batched BaseSolver.solve calls, Patch 1 tests whether *any* supplied
   model-input name occurs in the concatenated initial-condition expression.
   Patch 2 instead tests whether *all* supplied model-input names occur there.
   A model with initial condition `initial` and a differential equation involving
   the separate input `rate`, solved for two dictionaries containing both names,
   distinguishes these predicates. Patch 1 should raise the documented SolverError;
   Patch 2 should continue into integration.
2. Patch 1 guards against absent concatenated initial conditions; Patch 2 does
   not. This could differ if batched inputs reach that check with that expression
   unset. Validation confirmed that an undiscretised scalar ODE with a rate
   input reaches this check before automatic discretisation. Patch 1 solves
   the batch; Patch 2 raises AttributeError on None.pre_order. This is tested
   separately from the predicate difference using constant initial conditions.
3. Patch 2 uses the length of the filtered model-input list instead of the
   original input list for the batch guard. For ordinary documented batches,
   filtering retains one dictionary per supplied dictionary, so this alone is
   not expected to distinguish the patches.
4. Patch 2 constructs one empty input row per batch member in IDAKLU; Patch 1
   always constructs one row when the model has no inputs. An input-free ODE
   solved with a list of two empty dictionaries should expose the difference
   in the number of returned solutions (or successful completion).

## Targets and public call paths

- BaseSolver.solve: call the inherited method on CasadiSolver for the mixed
  initial-condition/rate-input batch. This isolates the intersection-versus-
  subset predicate without relying on IDAKLU's separate change.
- Simulation.solve: create an input-free scalar ODE and supply an IDAKLUSolver,
  then solve with two empty input dictionaries. Simulation delegates to
  BaseSolver.solve and IDAKLU integration, exposing the empty-input row count.
  This checks a different difference from the direct solver test.
- ElectrodeSOHSolver._check_esoh_feasible: this private method cannot be called
  directly under the interface rules. The public ElectrodeSOHSolver.solve
  accepts a single dictionary of capacity inputs, rather than a batch. Its
  feasibility checks use algebraic solves, not IDAKLU. Neither batch predicate
  nor the IDAKLU empty-input row change is expected to be reachable here through
  documented public inputs. No distinguishing test is currently identified.

## Validation

Final difftest results (all assertions observed):

- test_BaseSolver_solve_mixed_initial_and_rate_inputs: Patch 1 passes by
  raising SolverError with the asserted message; Patch 2 fails because it
  does not raise. Public discretisation ensures initial conditions exist.
- test_BaseSolver_solve_undiscretised_input_batch: Patch 1 passes, returning
  two trajectories with terminal values 2 and 3. Patch 2 raises AttributeError
  because concatenated_initial_conditions is None at the batch check.
- test_Simulation_solve_input_free_batch: Patch 2 passes, returning two
  trajectories with terminal values approximately exp(-1). Patch 1 raises
  ValueError: inputs has wrong number of rows. Expected 2 but got 1.

No validity warnings were reported. No private project attributes or methods
are accessed in the tests, and no project code is replaced.
