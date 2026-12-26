import keras
import pytest


class AggregatingMetric(keras.metrics.Metric):
    def __init__(self, aggregation="sum", name=None, dtype=None):
        super().__init__(name=name, dtype=dtype)
        self.aggregation = aggregation
        self.total = self.add_variable(
            shape=(), initializer="zeros", aggregation=aggregation, name="total"
        )

    def update_state(self, values):
        self.total.assign_add(keras.ops.sum(values))

    def result(self):
        return self.total

    def get_config(self):
        return {**super().get_config(), "aggregation": self.aggregation}


def test_Variable_init_Layer_add_weight_Metric_add_variable_from_config_aggregation_error():
    """Patch 1 corrects the invalid-aggregation diagnostic across public callers."""
    entry_points = (
        lambda: keras.Variable(0.0, aggregation="invalid"),
        lambda: keras.layers.Layer().add_weight(shape=(), aggregation="invalid"),
        lambda: keras.metrics.Metric().add_variable(
            shape=(), initializer="zeros", aggregation="invalid"
        ),
        lambda: AggregatingMetric.from_config({"aggregation": "invalid"}),
    )
    for entry_point in entry_points:
        with pytest.raises(ValueError) as error:
            entry_point()
        assert str(error.value) == (
            "Invalid value for argument `aggregation`. Expected "
            "one of `None`, `'none'`, `'mean'`, `'sum'`, "
            "`'only_first_replica'`. Received: aggregation=invalid"
        )
