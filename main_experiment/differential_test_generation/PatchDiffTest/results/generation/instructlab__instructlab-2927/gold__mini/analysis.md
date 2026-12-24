# Patch differences and test plan

The public `ilab model serve` command invokes the clickext wrapper, which calls
serve and then serve_backend. For the vLLM backend, serve_backend constructs
vllm.Server. Thus validation in either patch is reachable through the CLI.

Patch 1 validates the final vLLM argument list in Server.__init__, and only
compares tensor parallelism with device_count when CUDA is available. Patch 2
validates in serve_backend before constructing the server, compares against
CUDA device_count regardless of is_available, and validates configuration
arguments before appending CLI passthrough arguments.

Distinguishing input classes:

1. An explicit --gpus count exceeding the available count: Patch 2 exits with
   SystemExit(1) in serve_backend; Patch 1 translates it to tensor parallelism
   and raises ValueError in Server when CUDA is available.
2. A passthrough --tensor-parallel-size exceeding the GPU count: Patch 1 sees
   and rejects it in Server, whereas Patch 2's early validation does not see
   passthrough arguments and proceeds toward launching the server.
3. CUDA unavailable, explicit --gpus greater than device_count (zero): Patch 1
   skips CUDA validation and proceeds, whereas Patch 2 rejects the request.

Tests will invoke the public Click command using a temporary model directory.
Only external hardware discovery and subprocess execution may be replaced;
project objects will not be replaced. A deterministic external subprocess
sentinel can stop a successful launch path without starting a server. Runtime
observations will determine exact assertions and whether setup needs adjustment.

## Observed results

A temporary safetensors model with config and tokenizer files passes the real
backend detector. External subprocess.Popen is replaced with a deterministic
RuntimeError to prevent any actual server launch; the existing launch error
handler returns normally through the CLI (exit code zero). No project code is
replaced, and no source files or code objects are inspected.

Final difftest results:

- test_wrapper_gpu_overcommit: Patch 1 passes (ValueError naming tensor
  parallelism); Patch 2 fails (SystemExit(1)). This checks error reporting for
  explicit GPU allocation on CUDA hardware.
- test_wrapper_passthrough_overcommit: Patch 2 passes (CLI exit code zero after
  reaching the launch path); Patch 1 fails (ValueError). This checks whether
  validation includes arguments appended after the CLI separator.
- test_wrapper_without_cuda: Patch 1 passes (CLI exit code zero after reaching
  the launch path); Patch 2 fails (SystemExit(1)). This checks the availability
  guard independently from the passthrough ordering difference.

All three tests pass under exactly one patch, and difftest reported no validity
warnings. The zero exit codes describe existing error handling with an external
launch failure, not successful model serving.
