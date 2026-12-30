import os

os.environ["KERAS_BACKEND"] = "tensorflow"

import numpy as np
import tensorflow as tf

import keras
from keras.src import backend


def test_variable_init_initialize_normalizes_none_synchronization():
    """Patch 1 accepts None synchronization and allocates a NONE TF variable."""
    variable = keras.Variable([1.0, 2.0], synchronization=None)
    assert variable.synchronization == "none"
    assert variable.value.synchronization == tf.VariableSynchronization.NONE


def test_layer_add_weight_assign_add_aggregates_only_increment():
    """Patch 2 adds the summed delta without summing the old weight again."""
    strategy = tf.distribute.MirroredStrategy(["CPU:0", "CPU:1"])
    with strategy.scope():
        layer = keras.layers.Layer()
        weight = layer.add_weight(
            shape=(),
            initializer=keras.initializers.Constant(2),
            aggregation="sum",
        )

    def step():
        replica = tf.distribute.get_replica_context().replica_id_in_sync_group
        weight.assign_add(tf.cast(replica + 1, tf.float32))

    strategy.run(step)
    assert weight.numpy() == 5.0


def test_variable_assign_sub_aggregates_only_decrement():
    """Patch 2 subtracts the summed delta without summing the old value again."""
    strategy = tf.distribute.MirroredStrategy(["CPU:0", "CPU:1"])
    with strategy.scope():
        variable = keras.Variable(10.0, aggregation="sum")

    def step():
        replica = tf.distribute.get_replica_context().replica_id_in_sync_group
        variable.assign_sub(tf.cast(replica + 1, tf.float32))

    strategy.run(step)
    assert variable.numpy() == 7.0


def test_precision_init_add_variable_on_read_after_stateless_scope_exit():
    """Patch 1 initializes deferred Precision counters with ON_READ synchronization."""
    with backend.StatelessScope():
        precision = keras.metrics.Precision(thresholds=[0.4, 0.8])

    assert precision.true_positives.value.synchronization == tf.VariableSynchronization.ON_READ
    assert precision.false_positives.value.synchronization == tf.VariableSynchronization.ON_READ


def test_mean_update_state_preserves_replica_local_means():
    """Patch 1 retains separate replica means until cross-replica reading."""
    strategy = tf.distribute.MirroredStrategy(["CPU:0", "CPU:1"])
    with strategy.scope():
        mean = keras.metrics.Mean()

    def step():
        replica = tf.distribute.get_replica_context().replica_id_in_sync_group
        offset = tf.cast(replica, tf.float32) * 6
        mean.update_state(tf.constant([1.0, 3.0]) + offset)
        return mean.result()

    results = strategy.run(step)
    local_means = [value.numpy() for value in strategy.experimental_local_results(results)]
    np.testing.assert_array_equal(local_means, [2.0, 8.0])


def test_seed_generator_init_exposes_default_state_synchronization():
    """Patch 1 exposes auto synchronization on the seeded state variable."""
    generator = keras.random.SeedGenerator(42)
    assert generator.state.synchronization == "auto"
