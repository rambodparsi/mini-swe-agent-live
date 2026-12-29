# Patch comparison and test plan

This analysis uses the supplied diffs and call traces, not source inspection.
All proposed observations use public constructors, properties, assignments,
TensorFlow distribution APIs, and metric methods.

## Direct differences

* Common Variable.__init__: only Patch 2 accepts a synchronization keyword,
  validates its values, normalizes None to `none`, and exposes the setting.
  An invalid string should raise ValueError in Patch 2, versus an unexpected
  keyword TypeError in Patch 1. This tests validation rather than a default.
* TensorFlow Variable._initialize: Patch 2 passes the requested synchronization
  to tf.Variable. Construct a nontrainable variable with explicit `on_read`
  synchronization, then inspect its public native value's synchronization.
  Patch 1 cannot construct that requested variable. No private method call is
  needed to exercise initialization.
* Variable.assign_add / assign_sub: Patch 1 uses native delta updates outside
  stateless scope; Patch 2 retains read/modify/assign. With two replicas,
  aggregation=sum and an initial value of 10, replica increments 1 and 2
  should produce 13 with Patch 1 versus 23 with Patch 2. For subtraction the
  corresponding results should be 7 versus 17. The old value is included in
  the aggregation only by the inherited read/modify/assign path. These are
  separate operations with opposite signed deltas.
* Metric.add_variable: Patch 2 requests on_read synchronization whereas Patch
  1 leaves the TensorFlow default (on_write under MirroredStrategy). A public
  cross-replica assignment of 8 to a sum-aggregated metric variable should
  distribute the assigned total as 4 per replica only under Patch 2; Patch 1
  should assign 8 to each replica.

## Indirect targets

* Layer.add_weight: its constructor call does not forward a synchronization
  option. Both patches construct the same native variable with the default
  auto synchronization. There is no distinct difference in this construction
  method; subsequent assign_add/sub differences are tested directly above.
* StatelessScope.__exit__: exiting the outer scope initializes deferred
  variables. Construct an explicitly on_read variable from a callable inside
  a stateless scope, exit, and observe the native synchronization and value.
  This exercises the deferred rather than immediate initialization path.
* Mean.update_state: both patches can give the same cross-replica result, but
  replica-local results differ. Give replica 0 the value 1 and replica 1 the
  value 3. After updating, Patch 1's synchronized state gives each replica
  mean 2, whereas Patch 2's on_read state gives local means 1 and 3.
* Precision.__init__: its true-positive and false-positive variables are made
  by Metric.add_variable. Under MirroredStrategy their native public
  synchronization properties should be ON_READ only under Patch 2. This
  checks the constructor's two accumulator variables, without updating them.
* SeedGenerator.__init__: the constructor still forwards the same arguments
  and gets the same default auto synchronization in both patches. No distinct
  difference in construction or initial seed state is evident. Later variable
  updates are not differences in this constructor.

## Validation

The values above are hypotheses until checked with difftest. Assertions will
be kept only if observed under a patch, and this file will record outcomes.

## First difftest observations and refinement

The initial eight tests all passed under exactly one patch, with no validity
warnings. Patch 1 passed the increment/decrement assertions (13 and 7).
Patch 2 passed invalid-option validation, explicit native initialization,
metric assignment (local values 4 and 4), local means (1 and 3), deferred
initialization, and precision native synchronization assertions.

Although Layer.add_weight and SeedGenerator.__init__ have identical numeric
construction behavior, their returned/state variables do expose an additional
public property in Patch 2. The final suite includes one shared test for both
factories' default synchronization metadata, avoiding two redundant tests of
that same difference. No private fields are inspected. This supersedes the
initial no-construction-difference assessment for those two targets.

The deferred initialization test was refined to create a metric variable
through Metric.add_variable without the new keyword. Both patches therefore
reach StatelessScope.__exit__. Its nonzero initializer reveals the difference
numerically: two on-read replicas each initialized to one read as two in
Patch 2, versus a mirrored read of one in Patch 1.

## Final observed outcomes

The refined nine-test suite distinguishes all ten targets: two tests pass only
with Patch 1 (native increment and decrement); the other seven pass only with
Patch 2. Both patches reach deferred initialization in the revised scope test,
and Patch 2's observed cross-replica value is [2, 2]. The shared factory test
observes ['auto', 'auto'] with Patch 2 and absent properties with Patch 1.
Every retained assertion has passed with the indicated patch in difftest.
No validity warnings were emitted. Test names explicitly identify their target
methods; the target report maps the shared test to both factory constructors.
