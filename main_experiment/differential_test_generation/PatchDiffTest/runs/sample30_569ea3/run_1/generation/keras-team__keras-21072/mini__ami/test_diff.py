import numpy as np
import pytest
import tensorflow as tf
import keras
from keras.src import backend


def mirrored():
    return tf.distribute.MirroredStrategy(devices=['CPU:0', 'CPU:1'])


def test_variable_init_rejects_invalid_synchronization():
    """Patch 2 validates the new constructor synchronization argument."""
    with pytest.raises(ValueError, match='Invalid value for argument `synchronization`'):
        keras.Variable([1.0], synchronization='invalid')


def test_variable_initialize_on_write():
    """Patch 2 forwards explicit synchronization to the native initializer."""
    variable = keras.Variable([1.0, 2.0], synchronization='on_write')
    assert variable.value.synchronization == tf.VariableSynchronization.ON_WRITE


def test_variable_assign_add_aggregates_only_delta():
    """Patch 1 adds only replica increments to a nonzero mirrored variable."""
    strategy = mirrored()
    with strategy.scope():
        variable = keras.Variable(5.0, aggregation='sum')
    strategy.run(lambda: variable.assign_add(tf.constant(2.0)))
    assert float(variable.numpy()) == 9.0


def test_variable_assign_sub_aggregates_only_delta():
    """Patch 1 subtracts only replica decrements from mirrored state."""
    strategy = mirrored()
    with strategy.scope():
        variable = keras.Variable(10.0, aggregation='sum')
    strategy.run(lambda: variable.assign_sub(tf.constant(3.0)))
    assert float(variable.numpy()) == 4.0


def test_metric_add_variable_on_read():
    """Patch 2 creates metric state with native on-read synchronization."""
    metric = keras.metrics.Metric()
    variable = metric.add_variable(shape=(), initializer='zeros')
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_layer_add_weight_default_synchronization():
    """Patch 2 exposes the default synchronization policy on layer weights."""
    layer = keras.layers.Layer()
    variable = layer.add_weight(shape=(2,), initializer='zeros')
    assert variable.synchronization == 'auto'


def test_stateless_scope_exit_initializes_metric_on_read():
    """Patch 2 preserves metric synchronization during deferred initialization."""
    with backend.StatelessScope():
        metric = keras.metrics.Metric()
        variable = metric.add_variable(shape=(2,), initializer='ones')
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ
    np.testing.assert_array_equal(variable.numpy(), [1.0, 1.0])


def test_mean_update_state_replica_local_totals():
    """Patch 2 retains unaggregated Mean totals in each replica."""
    strategy = mirrored()
    with strategy.scope():
        metric = keras.metrics.Mean()
    strategy.run(lambda: metric.update_state(tf.constant([1.0, 3.0])))
    totals = strategy.experimental_local_results(metric.total.value)
    np.testing.assert_array_equal([float(x.numpy()) for x in totals], [4.0, 4.0])


def test_precision_init_replica_local_counters():
    """Patch 2 gives Precision counters replica-local on-read state."""
    strategy = mirrored()
    with strategy.scope():
        metric = keras.metrics.Precision(thresholds=0.5)
    def update():
        replica = tf.distribute.get_replica_context().replica_id_in_sync_group
        metric.update_state(tf.constant([1]), tf.reshape(tf.cast(replica, tf.float32), [1]))
    strategy.run(update)
    counters = strategy.experimental_local_results(metric.true_positives.value)
    np.testing.assert_array_equal([x.numpy() for x in counters], [[0.0], [1.0]])


def test_seed_generator_init_default_synchronization():
    """Patch 2 exposes default synchronization on SeedGenerator state."""
    generator = keras.random.SeedGenerator(42)
    assert generator.state.synchronization == 'auto'
