# Patch comparison

The supplied patches change the batched-input guard in BaseSolver.solve and the
zero-column input array constructed by IDAKLUSolver.

## BaseSolver.solve

For two or more model input dictionaries, write A for the union of their keys
and N for the names of nodes in the concatenated initial-condition expression.
Patch 1 rejects exactly when A is nonempty and A is a subset of N. Patch 2
rejects when A intersects N. Thus nonempty, partial overlap is distinguishing:
Patch 1 proceeds and Patch 2 raises SolverError. Both allow empty A, both reject
nonempty A contained in N, and both allow disjoint A and N.

Two relevant input classes are:

* Actual initial-condition dependence: use a state initialized by input
  `initial` and driven by input `rate`, with a list of two dictionaries.
  The names overlap only partially. Keep `initial` equal across dictionaries
  to avoid relying on support for distinct batched initial states.
* Incidental expression-node name overlap: a constant initial condition has a
  vector node name. Use that public name as one RHS input name and `rate` as
  another. The guard compares names, not InputParameter identities. Patch 2
  rejects this even though the initial condition has no input dependence.

The outer condition changes from len(inputs_list) to len(model_inputs_list).
For normal supported dictionary/list arguments the model-input preparation
preserves the batch cardinality; no separate observable difference is established
for this change. Tests will not manipulate internal input preparation.

## IDAKLUSolver

For a nonempty batch of length n, both patches construct a float array of shape
(n, 0) when there are no inputs. The differing NumPy constructors do not provide
a semantic distinction for such batches. An empty batch is not a useful
supported solve request; no test will rely on its handling.

## Target coverage and public call paths

* BaseSolver.solve: call the inherited solve method through CasadiSolver, with
  two RHS inputs and constant initial state. One input's name equals the vector
  initial-condition node name. Expect Patch 2's documented SolverError and
  Patch 1's successful completion. This isolates name-collision behavior.
* Simulation.solve: use a minimal BaseModel with actual initial-condition input
  `initial` and RHS input `rate`; pass a two-dictionary batch through Simulation
  to CasadiSolver and hence BaseSolver.solve. Expect rejection only in Patch 2.
* ElectrodeSOHSolver._check_esoh_feasible: this is private and cannot be invoked
  directly under the test rules. Its public entry point is ElectrodeSOHSolver.solve.
  The supplied call trace shows internal AlgebraicSolver.solve calls for an eSOH
  input dictionary (capacities), not batched dictionaries. The changed guard is
  not entered on that path, and AlgebraicSolver does not use IDAKLUSolver's
  changed integration code. No supported distinguishing input is identified
  for this target; do not manufacture one by replacing internal methods.

Tests assert the partial-overlap SolverError behavior, subject to verification
with difftest. They neither inspect source nor replace project code.

## Observed validation

`difftest /work/test_diff.py` confirms both final tests pass under Patch 2.
Under Patch 1 and the base commit, both fail with `DID NOT RAISE SolverError`:
the solve calls complete without the initial-condition guard exception.
No validity warnings were reported. The direct solver test explicitly prepares
the model using public Discretisation.process_model before solving; a vector
initial condition retains the non-input node name needed for that test.
