import os

os.environ['KERAS_BACKEND'] = 'tensorflow'

import keras
import pytest
import tensorflow as tf


def test_Variable_init_rejects_invalid_synchronization():
    """Patch 1 validates synchronization values rather than rejecting the keyword."""
    with pytest.raises(ValueError, match='Invalid value for argument `synchronization`'):
        keras.Variable(2., trainable=False, synchronization='bad')


def test_Variable_initialize_maps_on_read():
    """Patch 1 passes explicit on-read synchronization to native initialization."""
    variable = keras.Variable(2., trainable=False, synchronization='on_read')
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_Variable_assign_add_aggregates_only_increment():
    """Patch 2 aggregates only replica increments, not the old value too."""
    strategy = tf.distribute.MirroredStrategy(['CPU:0', 'CPU:1'])
    with strategy.scope():
        variable = keras.Variable(10., aggregation='sum')
    strategy.run(lambda: variable.assign_add(1.))
    assert float(variable.numpy()) == 12.


def test_Variable_assign_sub_aggregates_only_decrement():
    """Patch 2 subtracts summed replica decrements without doubling old state."""
    strategy = tf.distribute.MirroredStrategy(['CPU:0', 'CPU:1'])
    with strategy.scope():
        variable = keras.Variable(10., aggregation='sum')
    strategy.run(lambda: variable.assign_sub(1.))
    assert float(variable.numpy()) == 8.


def test_Metric_add_variable_uses_on_read():
    """Patch 1 creates directly added metric state with on-read synchronization."""
    strategy = tf.distribute.MirroredStrategy(['CPU:0', 'CPU:1'])
    with strategy.scope():
        metric = keras.metrics.Metric()
        variable = metric.add_variable(shape=(), initializer='zeros')
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_Layer_add_weight_exposes_default_synchronization():
    """Patch 1 exposes default synchronization metadata on layer weights."""
    layer = keras.layers.Layer()
    weight = layer.add_weight(shape=(), initializer='ones')
    assert weight.synchronization == 'auto'


def test_StatelessScope_exit_preserves_metric_synchronization():
    """Patch 1 preserves on-read metric synchronization through deferred scope exit."""
    with keras.StatelessScope():
        metric = keras.metrics.Metric()
        variable = metric.add_variable(shape=(2,), initializer='ones')
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_Mean_update_state_keeps_replica_local_totals():
    """Patch 1 accumulates local rather than mirrored global totals per replica."""
    strategy = tf.distribute.MirroredStrategy(['CPU:0', 'CPU:1'])
    with strategy.scope():
        metric = keras.metrics.Mean()

    def step():
        metric.update_state([1., 3.])
        return tf.identity(metric.total.value)

    totals = strategy.run(step)
    assert [float(t.numpy()) for t in strategy.experimental_local_results(totals)] == [4., 4.]


def test_Precision_init_uses_on_read_accumulators():
    """Patch 1 constructs Precision true-positive state with on-read synchronization."""
    strategy = tf.distribute.MirroredStrategy(['CPU:0', 'CPU:1'])
    with strategy.scope():
        metric = keras.metrics.Precision(thresholds=[0.4, 0.9])
    assert metric.true_positives.value.synchronization == tf.VariableSynchronization.ON_READ


def test_SeedGenerator_init_exposes_default_synchronization():
    """Patch 1 exposes default synchronization metadata on seed generator state."""
    generator = keras.random.SeedGenerator(42)
    assert generator.state.synchronization == 'auto'
