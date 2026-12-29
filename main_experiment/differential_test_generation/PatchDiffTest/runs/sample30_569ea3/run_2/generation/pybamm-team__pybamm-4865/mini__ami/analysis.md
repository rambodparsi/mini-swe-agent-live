# Patch comparison and test plan

Both patches reject an overlap between input names and initial-condition node
names; `&` and `intersection` have the same meaning here. Mixed input names
therefore do not distinguish these patches.

Patch 1 additionally skips traversing initial conditions when the union of
input names is empty, or when concatenated initial conditions are None. Patch 2
always traverses that expression in this block. A fresh, undiscretised scalar
model (whose initial-condition expression has not yet been concatenated) is a
candidate input: public BaseSolver.solve is responsible for setup. Probe both
empty inputs and sensitivity inputs. Simulation.solve builds models before
calling the solver, so its normal setup may remove this difference.

Patch 2 also changes IDAKLU's empty input matrix from one row to one row per
input dictionary. Passing a list of multiple empty dictionaries for a model
with no input parameters should expose this via BaseSolver.solve, and via
Simulation.solve, which forwards inputs to that method. Check solution count
and returned state values, without observing the internal matrix.

ElectrodeSOHSolver._check_esoh_feasible is private, so it must not be invoked
directly under the test rules. Its supplied call trace uses AlgebraicSolver,
not IDAKLU, and normal eSOH inputs have capacity parameters and constructed
initial conditions. The common intersection predicate should behave identically
there. Investigate through the public ElectrodeSOHSolver.solve entry point; if
no supported public route exposes a difference, report no distinguishing test
rather than modifying or calling private implementation details.

All candidate observations below will be validated with difftest before final
assertions are retained.

# Validated observations

- A single empty input dictionary, including a one-element list, does not
  expose the guard difference. A list of two empty dictionaries does.
- `CasadiSolver().solve(fresh_model, [0, 1], inputs=[{}, {}], nproc=1)`
  succeeds under Patch 1, returning two solutions, with the first trajectory
  equal to exp(-1) at time 1 within relative tolerance 1e-4. Under Patch 2 it
  raises AttributeError because the initial-condition traversal receives None.
  This isolates BaseSolver's guard difference without using IDAKLU.
- `Simulation(fresh_model, solver=IDAKLUSolver()).solve([0, 1],
  inputs=[{}, {}])` succeeds under Patch 2, returning two solutions whose
  final values equal exp(-1) within relative tolerance 1e-3. Under Patch 1 it
  raises ValueError: inputs has wrong number of rows; expected 2 but got 1.
  Simulation's model-building step allows this call to reach the separate
  IDAKLU matrix-shape difference.
- A public ElectrodeSOHSolver.solve with Mohtat2020's evaluated Q_Li, Q_n,
  and Q_p succeeded under both patches and returned the upper voltage 4.2
  within absolute tolerance 1e-5. This probe was not retained as a differential
  test. No distinguishing supported public input was found for the private
  feasibility method. It uses AlgebraicSolver, so the IDAKLU batch change is
  irrelevant; its standard parameterised model does not expose the missing
  concatenated-initial-condition case. Direct calls to the private method and
  replacement of its internal models are prohibited by the test rules.

Final tests each isolate a different change, use only public model/solver
interfaces, and were observed passing on their respective patch with difftest.
