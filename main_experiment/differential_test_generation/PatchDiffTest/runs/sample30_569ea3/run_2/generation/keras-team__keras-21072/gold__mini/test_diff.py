import numpy as np
import tensorflow as tf

import keras
from keras.src import backend


def test_variable_init_initializes_on_read_storage():
    """Patch 1 accepts on-read construction and initializes matching storage."""
    variable = keras.Variable(
        [1.0, 2.0], trainable=False, synchronization="on_read"
    )
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_variable_assign_add_distributed_delta():
    """Patch 2 aggregates only the increment of a SUM variable."""
    strategy = tf.distribute.MirroredStrategy(["CPU:0", "CPU:1"])
    with strategy.scope():
        variable = keras.Variable(3.0, trainable=False, aggregation="sum")
    strategy.run(lambda: variable.assign_add(1.0))
    np.testing.assert_allclose(variable.numpy(), 5.0)


def test_variable_assign_sub_distributed_delta():
    """Patch 2 aggregates only the decrement of a SUM variable."""
    strategy = tf.distribute.MirroredStrategy(["CPU:0", "CPU:1"])
    with strategy.scope():
        variable = keras.Variable(3.0, trainable=False, aggregation="sum")
    strategy.run(lambda: variable.assign_sub(1.0))
    np.testing.assert_allclose(variable.numpy(), 1.0)


def test_metric_add_variable_on_read():
    """Patch 1 creates on-read state through Metric.add_variable."""
    metric = keras.metrics.Metric()
    variable = metric.add_variable(shape=(), initializer="zeros", name="counter")
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_layer_add_weight_default_synchronization():
    """Patch 1 exposes the default synchronization on a layer weight."""
    weight = keras.layers.Layer().add_weight(shape=(), initializer="ones")
    assert getattr(weight, "synchronization", None) == "auto"


def test_stateless_scope_exit_initializes_metric_on_read():
    """Patch 1 preserves on-read metric state during deferred initialization."""
    with backend.StatelessScope():
        metric = keras.metrics.Metric()
        variable = metric.add_variable(shape=(2,), initializer="ones")
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_mean_update_state_keeps_local_totals():
    """Patch 1 retains distinct replica-local metric totals after updates."""
    strategy = tf.distribute.MirroredStrategy(["CPU:0", "CPU:1"])
    with strategy.scope():
        metric = keras.metrics.Mean()
    values = strategy.experimental_distribute_values_from_function(
        lambda context: tf.cast(context.replica_id_in_sync_group + 1, tf.float32)
    )
    strategy.run(metric.update_state, args=(values,))
    totals = strategy.experimental_local_results(metric.total.value)
    np.testing.assert_allclose([value.numpy() for value in totals], [1.0, 2.0])


def test_precision_init_on_read_counters():
    """Patch 1 constructs Precision counters with on-read synchronization."""
    precision = keras.metrics.Precision(thresholds=[0.25, 0.75])
    assert all(
        variable.value.synchronization == tf.VariableSynchronization.ON_READ
        for variable in precision.variables
    )


def test_seed_generator_init_default_synchronization():
    """Patch 1 exposes default synchronization on seed generator state."""
    generator = keras.random.SeedGenerator(42)
    assert getattr(generator.state, "synchronization", None) == "auto"
