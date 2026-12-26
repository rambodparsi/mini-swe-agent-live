# Patch comparison and test plan

This analysis uses the supplied patch hunks and call traces, not source-file inspection.

* Patch 1 leaves the common variable constructor and metric creation unchanged.
  Its TensorFlow `assign_add` / `assign_sub` implementations update the native
  resource directly (after casting and broadcasting) outside stateless scopes.
  Patch 2 retains read/arithmetic/assign updates. For sum-aggregated mirrored
  variables the latter can aggregate the previous value as well as the delta.
  A nonzero starting value and two CPU replicas should distinguish both methods.
* Patch 2 accepts and validates `synchronization`, exposes a public property,
  normalizes None to `none`, and maps the setting when creating native TensorFlow
  variables. Patch 1 does not accept the argument or expose that property.
  Invalid synchronization tests constructor validation; explicit on-write
  synchronization tests native initialization through construction.
* Metric.add_variable passes on-read synchronization only in Patch 2. Reading
  the resulting native variable's public synchronization property distinguishes
  creation policies. Precision constructs its counters through that method;
  replica-local counter values after distinct predictions can expose the
  on-read versus on-write policy without private state.
* Layer.add_weight and SeedGenerator construct ordinary backend variables.
  Their native default policy is not changed, but their returned variables gain
  the public `synchronization == 'auto'` property only in Patch 2. These routes
  can expose the new common-variable metadata without unsupported arguments.
* StatelessScope exit initializes deferred variables. A metric variable made
  with a callable initializer inside the scope should have native ON_READ
  synchronization after exit only in Patch 2. The assertion is on the public
  native value; no deferred/private initializer is called.
* Mean.update_state increments total and count. Patch 1 aggregates these updates
  immediately; Patch 2 keeps per-replica on-read state. Two replicas receiving
  the same finite batch should have different replica-local total values even
  when the final mean is the same.

All proposed tests use public constructors/methods/properties. Distribution
uses TensorFlow's public strategy interface. Runtime difftest results will
confirm or refine these candidate differences before final submission.

## Observed difftest results

All ten tests distinguish the patches; difftest emitted no validity warnings.

| Target | Observation |
| --- | --- |
| Common Variable constructor | Invalid synchronization raises the asserted ValueError in Patch 2; Patch 1 rejects the keyword with TypeError. |
| TensorFlow initialization | Explicit on-write construction produces native ON_WRITE in Patch 2; Patch 1 rejects the new keyword before initialization. |
| assign_add | Two replica increments of 2 from 5 produce 9 in Patch 1 and 14 in Patch 2. |
| assign_sub | Two replica decrements of 3 from 10 produce 4 in Patch 1 and 14 in Patch 2. |
| Metric.add_variable | Native synchronization is ON_READ in Patch 2 and AUTO in Patch 1. |
| Layer.add_weight | The returned weight exposes synchronization='auto' in Patch 2; the public property is absent in Patch 1. |
| StatelessScope exit | A deferred metric variable initializes to ones with ON_READ in Patch 2; native synchronization is AUTO in Patch 1. |
| Mean.update_state | Patch 2 has replica-local totals [4, 4]; Patch 1 fails that assertion. |
| Precision constructor | Its counters retain replica-local true-positive values [[0], [1]] in Patch 2; Patch 1 fails that assertion. |
| SeedGenerator constructor | Its state exposes synchronization='auto' in Patch 2; the public property is absent in Patch 1. |

The explicit on-write test exercises initialization through the public constructor,
not by directly calling the private initializer. The deferred test additionally
exercises native initialization in both versions through scope exit. Precision
is tested by updating counters created by its constructor, using deterministic
replica IDs rather than random inputs. Layer and seed tests intentionally check
the added public metadata, not a numerical default-policy change: neither patch
changes the default TensorFlow synchronization behavior for those callers.
