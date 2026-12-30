# Patch behavior analysis

Patch 1 adds a public `synchronization` constructor option and property to the
common Variable class. It validates the option, normalizes None to `none`, and
passes the corresponding TensorFlow enum when allocating a new TF variable.
Patch 2 has neither the option nor the property. Creating a Variable with an
explicit synchronization setting therefore distinguishes their constructors;
observing its public `value.synchronization` also exercises TF initialization.
Wrapping an existing TF Variable does not reallocate it and is not a useful
input for checking the new mapping.

Patch 1 also makes Metric.add_variable request on-read synchronization. Patch
2 leaves metric variables with TensorFlow's default synchronization. Precision
constructs its counters through Metric.add_variable, so its counters expose
this difference. Creating Precision in a StatelessScope defers allocation until
scope exit; inspecting its counter's public TF synchronization afterwards tests
Precision.__init__, Metric.add_variable, StatelessScope.__exit__, and TF
Variable._initialize together.

Patch 2 changes assign_add and assign_sub outside stateless scopes to native TF
increment/decrement operations. Patch 1 retains read/arithmetic/assign. Under
SUM aggregation in a multi-replica strategy with nonzero prior state, Patch 1
aggregates the prior state again, while Patch 2 aggregates only the delta.
Layer.add_weight can create such a variable through its aggregation parameter.
Explicitly initialized nonzero per-replica values and unequal per-replica deltas
will distinguish the update paths without relying on random data. Autocasting
is another candidate: Patch 1 reads the autocast value, while Patch 2 updates
the storage dtype directly. These candidates need runtime verification.

Mean.update_state calls assign_add on total and count. Its variables also come
from Metric.add_variable. Under distribution, Patch 1 has on-read variables
and Patch 2 has on-write variables with native increments. Ordinary per-replica
updates can produce the same final mean, but replica-local state observation
or cross-replica updates may distinguish them. Runtime probes will establish
an allowed, deterministic differentiating input.

Layer.add_weight and SeedGenerator.__init__ use the default Variable
constructor. Their default numerical initialization is unchanged, but their
returned variables gain the public synchronization property (`auto`) only in
Patch 1. For SeedGenerator an explicit integer seed avoids random behavior.
If possible, Layer.add_weight will instead be covered by the distributed
nonzero-state update test to avoid redundant property-only assertions.

All tests will use public methods/properties only. No project source inspection,
private state access, or project monkeypatching is needed. Runtime findings and
final test coverage will be recorded below after validation.

## Runtime observations and chosen tests

The initial difftest probes ran on base, Patch 1, and Patch 2, using two CPU
replicas. The final tests use only values actually observed in those probes:

* Explicit synchronization=None: Patch 1 reports `none` on the Keras variable
  and `VariableSynchronization.NONE` on its TF value; Patch 2 raises TypeError.
  This covers both common construction and immediate TF initialization.
* A SUM layer weight initialized to 2, incremented by 1 and 2 on the two
  replicas: Patch 1 ends at 7; Patch 2 ends at 5. The final test selects 5.
* A SUM variable initialized to 10, decremented by 1 and 2: Patch 1 ends at 17;
  Patch 2 ends at 7. The final test selects 7.
* Precision with thresholds [0.4, 0.8], created inside a StatelessScope: after
  exit both counters have ON_READ synchronization on Patch 1 and AUTO on
  Patch 2. One test covers Precision construction, Metric.add_variable,
  deferred initialization at scope exit, and TF allocation.
* Mean receives [1, 3] on replica zero and [7, 9] on replica one. Returning
  result() inside the replica step gives [2, 8] on Patch 1 and [5, 5] on Patch 2.
  The global result is 5 on both and is deliberately not used as a distinguisher.
* SeedGenerator(42).state has public synchronization `auto` on Patch 1;
  reading that property raises AttributeError on Patch 2. The initial seed
  state [42, 0] was identical and is deliberately not asserted.

No assertions depend on unobserved expectations. The autocast candidate was
not needed. There are six tests, shared across related targets rather than
repeating the same metric-construction distinction in separate tests.
