# Patch comparison

The public entry point under test is `lab.ilab`'s `model serve` command. Its Click wrapper invokes the serve command, which calls `serve_backend`. That function constructs the vLLM `Server`, so validation in either patch is observable through the command's result and exception.

Patch 1 validates the final vLLM argument list in `Server.__init__`, but only when `torch.cuda.is_available()` is true. Excess tensor parallelism raises `ValueError`. Patch 2 validates in `serve_backend`, using `torch.cuda.device_count()` unconditionally. Excess `--gpus` or configured tensor parallelism logs an error and exits with status 1. Its validation runs before arguments after `--` are appended.

Planned independent probes:

1. CUDA available, one GPU, `--gpus 2`: both reject the request, but Patch 1 exposes a ValueError and Patch 2 a SystemExit. This reveals their different public failure contracts.
2. CUDA available, one GPU, `-- --tensor-parallel-size 2`: Patch 1 rejects the final argument list; Patch 2 does not validate the passthrough value and reaches server launch. A replacement for external subprocess launching stops execution without starting a model server.
3. CUDA unavailable, zero enumerated GPUs, `--gpus 1`: Patch 1 deliberately leaves non-CUDA validation to vLLM and reaches process launch, while Patch 2 rejects the request before launch. This reveals the different applicability to CPU/non-CUDA backends.

Only third-party CUDA queries and the standard-library subprocess launcher will be replaced. No project code is replaced or inspected by the tests. Each CLI invocation uses the documented DEFAULT configuration and an explicit vLLM backend. Assertions will be checked against actual difftest results and revised if the CLI transforms the exceptions.

## Observations from difftest

An empty model directory is rejected by backend detection before either validation path. The tests now create a minimal valid safetensors directory using the public safetensors writer and deterministic tensors, following the repository's model-fixture pattern.

With this model, both CUDA tests observe Patch 1's ValueError with the specific GPU-count message. Patch 2 fails those assertions. For the non-CUDA probe, the external launch-stopping RuntimeError is handled by the serving code: Patch 1 returns without a CLI exception, whereas Patch 2 raises SystemExit(1). The final non-CUDA test checks this observed CLI result rather than assuming launch exceptions propagate.

Final difftest verification: all three tests pass under Patch 1 and fail under Patch 2. Under the base commit only the non-CUDA test passes. No validity warnings were reported.
