"""Behavioral differences between native updates and synchronization support."""
import numpy as np
import pytest
import tensorflow as tf

from keras import layers, metrics, random
from keras.src import backend


@pytest.fixture(scope="module")
def strategy():
    return tf.distribute.MirroredStrategy(["CPU:0", "CPU:1"])


def test_Variable_init_Layer_add_weight_SeedGenerator_init_default_synchronization():
    """Default variable factories expose automatic synchronization in Patch 2."""
    variable = backend.Variable([1.0])
    weight = layers.Layer().add_weight(shape=(1,), initializer="ones")
    state = random.SeedGenerator(42).state
    assert [v.synchronization for v in (variable, weight, state)] == ["auto"] * 3


def test_Variable_initialize_on_read():
    """Explicit ON_READ synchronization reaches the native variable constructor."""
    variable = backend.Variable(
        [1.0, 2.0], trainable=False, synchronization="on_read"
    )
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ
    np.testing.assert_array_equal(variable.numpy(), [1.0, 2.0])


def test_Variable_assign_add_aggregates_only_increment(strategy):
    """SUM aggregation must not aggregate the old value during native add."""
    with strategy.scope():
        variable = backend.Variable(10.0, aggregation="sum", trainable=False)
    strategy.run(lambda: variable.assign_add(1.0))
    assert float(variable.numpy()) == 12.0


def test_Variable_assign_sub_aggregates_only_decrement(strategy):
    """SUM aggregation must not aggregate the old value during native subtract."""
    with strategy.scope():
        variable = backend.Variable(10.0, aggregation="sum", trainable=False)
    strategy.run(lambda: variable.assign_sub(1.0))
    assert float(variable.numpy()) == 8.0


def test_Metric_add_variable_Precision_init_StatelessScope_exit_read_synchronization():
    """Scope exit initializes deferred metric and precision state with ON_READ."""
    with backend.StatelessScope():
        metric = metrics.Metric()
        extra = metric.add_variable(shape=(), initializer="zeros", name="extra")
        precision = metrics.Precision(thresholds=[0.25, 0.75])
    for variable in [extra] + precision.variables:
        assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_Mean_update_state_keeps_replica_local_results(strategy):
    """ON_READ metric state retains unequal observations separately per replica."""
    with strategy.scope():
        mean = metrics.Mean()
    def update_and_read():
        replica = tf.distribute.get_replica_context().replica_id_in_sync_group
        mean.update_state(tf.cast(replica + 1, tf.float32))
        return mean.result()
    results = strategy.run(update_and_read)
    actual = [float(x.numpy()) for x in strategy.experimental_local_results(results)]
    assert actual == [1.0, 2.0]
