"""Public-interface regression tests for variable synchronization and updates."""
import numpy as np
import pytest
import tensorflow as tf
import keras


def test_Variable_assign_add_result_after_later_assignment():
    """Native increment results remain connected to the updated storage."""
    variable = keras.Variable([1.0, 2.0])
    result = variable.assign_add([3.0, 4.0])
    variable.assign([9.0, 10.0])
    np.testing.assert_array_equal(np.asarray(result), [9.0, 10.0])


def test_Variable_assign_sub_result_after_later_assignment():
    """Native decrement results remain connected to the updated storage."""
    variable = keras.Variable([5.0, 8.0])
    result = variable.assign_sub([1.0, 2.0])
    variable.assign([9.0, 10.0])
    np.testing.assert_array_equal(np.asarray(result), [9.0, 10.0])


def test_Variable__init___initialize_map_synchronization_on_read():
    """Explicit read synchronization is accepted and mapped to TensorFlow."""
    variable = keras.Variable([1.0], trainable=False, synchronization='on_read')
    assert variable.synchronization == 'on_read'
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_Variable__init__invalid_synchronization():
    """Unknown synchronization settings raise the new validation ValueError."""
    with pytest.raises(ValueError, match='Invalid value for argument `synchronization`'):
        keras.Variable([1.0], synchronization='invalid')


def test_Layer_add_weight_default_synchronization():
    """Layer-created weights expose the new auto synchronization default."""
    weight = keras.layers.Layer().add_weight(shape=(2,), initializer='zeros')
    assert weight.synchronization == 'auto'


def test_StatelessScope__exit__deferred_synchronization():
    """Deferred metric state is read-synchronized after scope exit."""
    with keras.StatelessScope():
        metric = keras.metrics.Metric()
        variable = metric.add_variable(shape=(2,), initializer='ones')
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ
    np.testing.assert_array_equal(np.asarray(variable), [1.0, 1.0])


def test_Metric_add_variable_read_synchronization():
    """Metric state requests read synchronization rather than the TF default."""
    metric = keras.metrics.Metric()
    variable = metric.add_variable(shape=(), initializer='zeros')
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_Precision__init__counter_synchronization():
    """Precision constructs threshold counters with read synchronization."""
    metric = keras.metrics.Precision(thresholds=[0.25, 0.75])
    assert len(metric.variables) == 2
    for variable in metric.variables:
        assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_Variable_assign_add_distributed_increment_aggregation():
    """SUM aggregation combines increments without reaggregating old state."""
    strategy = tf.distribute.MirroredStrategy(devices=['/cpu:0', '/cpu:1'])
    with strategy.scope():
        variable = keras.Variable(10.0, aggregation='sum', trainable=False)
    strategy.run(lambda: variable.assign_add(tf.constant(1.0)))
    strategy.run(lambda: variable.assign_add(tf.constant(1.0)))
    np.testing.assert_array_equal(np.asarray(variable), 14.0)


def test_Variable_assign_sub_distributed_increment_aggregation():
    """SUM aggregation combines decrements without reaggregating old state."""
    strategy = tf.distribute.MirroredStrategy(devices=['/cpu:0', '/cpu:1'])
    with strategy.scope():
        variable = keras.Variable(10.0, aggregation='sum', trainable=False)
    strategy.run(lambda: variable.assign_sub(tf.constant(1.0)))
    strategy.run(lambda: variable.assign_sub(tf.constant(1.0)))
    np.testing.assert_array_equal(np.asarray(variable), 6.0)


def test_Mean_update_state_replica_local_results():
    """Read-synchronized Mean updates retain each replica's own observations."""
    strategy = tf.distribute.MirroredStrategy(devices=['/cpu:0', '/cpu:1'])
    with strategy.scope():
        metric = keras.metrics.Mean()
    values = strategy.experimental_distribute_values_from_function(
        lambda context: tf.cast(1 + 2 * context.replica_id_in_sync_group, tf.float32)
    )
    strategy.run(metric.update_state, args=(values,))
    results = strategy.run(metric.result)
    actual = [float(value.numpy()) for value in strategy.experimental_local_results(results)]
    np.testing.assert_array_equal(actual, [1.0, 3.0])
