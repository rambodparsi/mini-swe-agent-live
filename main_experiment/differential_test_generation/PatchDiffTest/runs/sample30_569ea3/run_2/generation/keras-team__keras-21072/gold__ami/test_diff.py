"""No differentiating tests found.

The only candidate difference in the supplied patches was the invalid
aggregation diagnostic. Runtime probes through Variable, Layer.add_weight,
Metric.add_variable, and Metric.from_config observed the same ValueError
message under both patches. See analysis.md for the observations.
"""
