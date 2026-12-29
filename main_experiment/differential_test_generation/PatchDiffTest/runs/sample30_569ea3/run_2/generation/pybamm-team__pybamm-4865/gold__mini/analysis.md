# Patch comparison

## BaseSolver.solve

Both patches collect the names of the model's retained inputs and compare them
with names of nodes in the concatenated initial-condition expression. Patch 1
uses a nonempty-set guard followed by subset; Patch 2 uses intersection.
Consequently a batch containing an initial-condition input and an independent
RHS input is allowed past this check by Patch 1 and rejected by Patch 2.
A two-member batch with `initial` in the initial condition and `rate` only in
the RHS reveals this difference. The test will observe the rejection through
the public IDAKLUSolver.solve method inherited from BaseSolver.

These are comparisons of names, not input-node identities. A separate input
class can therefore expose a false-positive rejection: an RHS input named
`Column vector of length 1` collides with the name of the discretised constant initial condition 1, while a
second RHS input has a different name. Patch 2 rejects this batch although
neither input actually controls the initial condition; Patch 1 permits it.
This will be exercised through Simulation.solve on a scalar model.

If the name sets are disjoint, empty, or all input names occur in the initial
conditions, the two new predicates agree. Patch 1 additionally changes the
batch-length check from the original to the model-filtered input list; normal
input filtering preserves the number of dictionaries, so no additional
supported distinguishing input has been identified there.

The IDAKLU changes construct floating arrays of shape (batch length, 0) by
different NumPy operations, with no entries to differ. For supported nonempty
batches this is equivalent. Empty input lists do not provide a usable solve
batch (the common setup requires its first member).

## ElectrodeSOHSolver._check_esoh_feasible

This helper is not a public interface and cannot be invoked directly under the
test rules. The public ElectrodeSOHSolver.solve takes one dictionary of scalar
capacity/stoichiometry inputs, not a batch. The supplied call trace shows the
helper invokes AlgebraicSolver.solve for feasibility calculations. Such
single-input solves do not enter either patch's batch guard and do not use
IDAKLU's integration method. No supported public input revealing a difference
on this path has been identified; no private helper will be called or mocked.

## Simulation.solve

Without an experiment, Simulation.solve forwards the input batch to its
solver after building the model. Thus the public simulation interface exposes
the same name-set check. The constant-name collision described above provides
a distinct input class from genuine input-dependent initial conditions.

## Validation plan

Use pytest exception assertions for the specific SolverError emitted by Patch
2, and confirm with difftest that Patch 1 reaches a successful solve instead.
Do not assert numerical trajectories for the batch whose varying initial
conditions are not consistently reinitialised. Tests will use only public
constructors and solve methods, with no inspection or replacement of project
code.

## First validation and adjustment

Difftest confirmed the genuine mixed-dependence batch passes the exception
assertion only under Patch 2. An initial trial using the pre-discretisation
scalar name `1.0` did not distinguish the patches. Observing the public
`concatenated_initial_conditions.name` after public discretisation showed
`Column vector of length 1`; the collision input was updated to that name.

## Final validation

The final difftest run reports two distinguishing tests and no validity
warnings. Both tests pass under Patch 2 and fail under Patch 1 (and base)
because no SolverError is raised there. The simulation test confirms that
name intersection can reject a batch even when its inputs affect only the
RHS, independently of the genuine initial-condition dependence exercised by
the direct solver test.
