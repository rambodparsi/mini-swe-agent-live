import numpy as np
import tensorflow as tf

from keras import initializers
from keras import layers
from keras import metrics
from keras import random
from keras.src import backend


def test_variable___init___and_initialize_explicit_on_read():
    """Explicit synchronization reaches the eager native TensorFlow variable."""
    variable = backend.Variable(
        [1.0], trainable=False, synchronization="on_read"
    )
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_variable_assign_add_aggregates_only_increment():
    """SUM replicas aggregate the increment without doubling prior vector state."""
    strategy = tf.distribute.MirroredStrategy(["CPU:0", "CPU:1"])
    with strategy.scope():
        variable = backend.Variable([10.0, 20.0], aggregation="sum")
    strategy.run(lambda: variable.assign_add(1.0))
    np.testing.assert_array_equal(variable.numpy(), [12.0, 22.0])


def test_variable_assign_sub_broadcast_decrement():
    """Native scalar subtraction preserves prior vector state under SUM."""
    strategy = tf.distribute.MirroredStrategy(["CPU:0", "CPU:1"])
    with strategy.scope():
        variable = backend.Variable([10.0, 20.0], aggregation="sum")
    strategy.run(lambda: variable.assign_sub(1.0))
    np.testing.assert_array_equal(variable.numpy(), [8.0, 18.0])


def test_metric_add_variable_native_synchronization():
    """Metric-created state requests native on-read synchronization."""
    metric = metrics.Mean()
    state = metric.add_variable(shape=(), initializer="zeros")
    assert state.value.synchronization == tf.VariableSynchronization.ON_READ


def test_layer_add_weight_default_synchronization_metadata():
    """Layer-created nontrainable weights expose the default synchronization mode."""
    weight = layers.Layer().add_weight(
        shape=(2,), initializer="zeros", trainable=False
    )
    assert weight.synchronization == "auto"


def test_stateless_scope___exit___initializes_requested_synchronization():
    """Deferred initialization on scope exit preserves explicit on-read mode."""
    with backend.StatelessScope():
        variable = backend.Variable(
            initializers.Ones(),
            shape=(2,),
            trainable=False,
            synchronization="on_read",
        )
    assert variable.value.synchronization == tf.VariableSynchronization.ON_READ


def test_mean_update_state_keeps_replica_local_totals():
    """On-read metric updates leave distinct totals local to each replica."""
    strategy = tf.distribute.MirroredStrategy(["CPU:0", "CPU:1"])
    with strategy.scope():
        metric = metrics.Mean()

    def update():
        replica = tf.distribute.get_replica_context().replica_id_in_sync_group
        metric.update_state(tf.cast(replica + 1, tf.float32))
        return tf.identity(metric.total.value)

    totals = strategy.run(update)
    values = [value.numpy() for value in strategy.experimental_local_results(totals)]
    np.testing.assert_array_equal(values, [1.0, 2.0])


def test_precision___init___creates_on_read_state():
    """Precision construction gives its true-positive state on-read mode."""
    precision = metrics.Precision()
    assert (
        precision.true_positives.value.synchronization
        == tf.VariableSynchronization.ON_READ
    )


def test_seed_generator___init___state_synchronization_metadata():
    """SeedGenerator state exposes the default synchronization metadata."""
    generator = random.SeedGenerator(42)
    assert generator.state.synchronization == "auto"
