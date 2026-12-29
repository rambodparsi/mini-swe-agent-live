import numpy as np
import pytest
import tensorflow as tf
import keras
from keras.src import backend


def strategy():
    return tf.distribute.MirroredStrategy(devices=['/cpu:0', '/cpu:1'])


def test_Variable__init___rejects_invalid_synchronization():
    """Patch 2 validates synchronization rather than rejecting the keyword."""
    with pytest.raises(ValueError, match='synchronization'):
        keras.Variable(0.0, synchronization='invalid')


def test_Variable_initialize_explicit_on_read():
    """Patch 2 forwards explicit synchronization during immediate initialization."""
    with strategy().scope():
        variable = keras.Variable(
            [2.0, 4.0], trainable=False, aggregation='sum',
            synchronization='on_read',
        )
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ
    np.testing.assert_array_equal(variable.numpy(), [4.0, 8.0])


def test_Variable_assign_add_aggregates_only_delta():
    """Patch 1 aggregates increments without counting the old value twice."""
    distribution = strategy()
    with distribution.scope():
        variable = keras.Variable(10.0, trainable=False, aggregation='sum')

    def update():
        delta = tf.cast(tf.distribute.get_replica_context().replica_id_in_sync_group + 1, tf.float32)
        variable.assign_add(delta)

    distribution.run(update)
    np.testing.assert_allclose(variable.numpy(), 13.0)


def test_Variable_assign_sub_aggregates_only_delta():
    """Patch 1 aggregates decrements without counting the old value twice."""
    distribution = strategy()
    with distribution.scope():
        variable = keras.Variable(10.0, trainable=False, aggregation='sum')

    def update():
        delta = tf.cast(tf.distribute.get_replica_context().replica_id_in_sync_group + 1, tf.float32)
        variable.assign_sub(delta)

    distribution.run(update)
    np.testing.assert_allclose(variable.numpy(), 7.0)


def test_Metric_add_variable_distributes_assigned_total():
    """Patch 2 splits a sum-aggregated metric assignment between replicas."""
    distribution = strategy()
    with distribution.scope():
        metric = keras.metrics.Metric()
        variable = metric.add_variable(shape=(), initializer='zeros', aggregation='sum')
        variable.assign(8.0)
    local = distribution.experimental_local_results(
        distribution.run(lambda: tf.identity(variable.value))
    )
    np.testing.assert_allclose([float(x.numpy()) for x in local], [4.0, 4.0])


def test_StatelessScope__exit___initializes_on_read_variable():
    """Patch 2 sums deferred metric initial values when reading across replicas."""
    with strategy().scope():
        with backend.StatelessScope():
            metric = keras.metrics.Metric()
            variable = metric.add_variable(
                shape=(2,), initializer='ones', aggregation='sum',
            )
        np.testing.assert_array_equal(variable.numpy(), [2.0, 2.0])


def test_Mean_update_state_preserves_replica_local_mean():
    """Patch 2 retains local means rather than synchronizing each update."""
    distribution = strategy()
    with distribution.scope():
        metric = keras.metrics.Mean()

    def update_and_read():
        replica = tf.distribute.get_replica_context().replica_id_in_sync_group
        metric.update_state(tf.cast(2 * replica + 1, tf.float32))
        return metric.result()

    local = distribution.experimental_local_results(distribution.run(update_and_read))
    np.testing.assert_allclose([float(x.numpy()) for x in local], [1.0, 3.0])


def test_Precision__init___creates_on_read_accumulators():
    """Patch 2 initializes both precision accumulators with on-read synchronization."""
    with strategy().scope():
        metric = keras.metrics.Precision(thresholds=[0.4, 0.9])
    assert [v.value.synchronization for v in metric.variables] == [
        tf.VariableSynchronization.ON_READ,
        tf.VariableSynchronization.ON_READ,
    ]


def test_Layer_add_weight_SeedGenerator__init___expose_default_synchronization():
    """Patch 2 exposes default synchronization on layer weights and seed state."""
    layer = keras.layers.Layer()
    weight = layer.add_weight(shape=(2,), initializer='zeros')
    generator = keras.random.SeedGenerator(42)
    assert [getattr(v, 'synchronization', None) for v in (weight, generator.state)] == [
        'auto', 'auto',
    ]
