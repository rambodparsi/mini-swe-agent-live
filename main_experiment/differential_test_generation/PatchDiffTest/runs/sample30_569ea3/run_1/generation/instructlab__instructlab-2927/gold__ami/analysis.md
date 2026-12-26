# Patch comparison and observable inputs

The public `ilab model serve` command runs through `clickext.wrapper`, then
`cli.model.serve.serve`, and finally `model.serve_backend.serve_backend`.
Thus the wrapper exposes changes in backend argument processing and validation.
The evaluation-only edit in Patch 1 is not on this call path.

1. Explicit zero GPUs: Patch 1 uses `gpus is not None`, so `--gpus 0`
   adds a tensor-parallel-size of zero and warns if a configured value exists.
   Patch 2 treats zero as omitted and instead validates the configured value.
   Input: zero GPUs and an existing tensor-parallel-size of one with one GPU
   available. The override warning distinguishes these paths.
2. Explicit GPU count above availability: Patch 1 forwards the value; Patch 2
   logs an error and exits with status 1 before starting the server.
   Input: `--gpus 2` and one available GPU.
3. Omitted GPU count and oversized configured tensor parallelism: Patch 1
   forwards the configuration unchanged; Patch 2 validates it and exits 1.
   Input: no `--gpus`, configured tensor-parallel-size two, one available GPU.
   CLI passthrough arguments are appended after this validation, so the value
   must be supplied via the public configuration file rather than passthrough.

Tests will use the public CLI with a minimal valid model directory. Only
external hardware discovery and process creation will be replaced. Stopping
external process creation prevents server startup without replacing project
code. Assertions will be finalized after observing difftest results.

## Observed results

The final difftest run confirms all three distinctions through captured public
CLI logging (the application routes these messages into Click's output rather
than pytest's caplog):

- `test_wrapper_explicit_excess_gpus`: passes Patch 2, fails Patch 1;
  observes `Specified --gpus value (2) exceeds available GPUs (1).`.
- `test_wrapper_configured_excess_parallelism`: passes Patch 2, fails Patch 1;
  observes `Invalid --tensor-parallel-size (2) value.`.
- `test_wrapper_zero_gpu_override`: passes Patch 1, fails Patch 2;
  observes `Using value of the --gpus flag.` for explicit zero with a
  configured tensor-parallel size of one.

All three tests fail on the unpatched base. No project implementation is
replaced or inspected by the tests. The model files and YAML configuration
are ordinary CLI inputs; the two replacements are PyTorch hardware discovery
and standard-library subprocess creation. The tests assert only the relevant
validation/override message, not downstream model-serving behavior.
