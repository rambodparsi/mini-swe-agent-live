# Behavioral differences and CLI coverage

The public `lab.ilab` Click command invokes the clickext `wrapper`, then the
model serve command and `serve_backend`. On the vLLM branch that function
constructs a real `vllm.Server`. No project functions need replacement.

1. Explicit `--gpus` larger than the CUDA device count: Patch 2 exits before
   constructing a server, reporting the invalid `--gpus` value. Patch 1 turns
   that option into a tensor-parallel argument and validates it in the server
   constructor (when CUDA is available), with a different error diagnostic.
   Input: `model serve --backend vllm --gpus 2`, one available CUDA device.
2. Passthrough tensor parallelism: Patch 2 checks configuration before appending
   `ctx.args`, so a tensor-parallel option supplied after `--` escapes its check.
   Patch 1 checks the final argument list. Input: `model serve --backend vllm --
   --tensor-parallel-size 2`, one available CUDA device. A stub of the external
   subprocess launch can safely expose whether startup is attempted.
3. Non-CUDA backends: Patch 1 intentionally skips device-count validation when
   CUDA is unavailable; Patch 2 always compares against the CUDA device count.
   Input: configured `vllm_args: [--tensor-parallel-size, '1']`, CUDA unavailable
   and zero devices. Patch 2 rejects this; Patch 1 proceeds to startup.

Use real CLI configuration, a temporary local model path, deterministic torch
CUDA query stubs, and (where needed) an external subprocess launch sentinel.
Assertions will be selected from actual difftest observations. These three
cases cover different input paths rather than repeating one oversized-value
case through identical parsing paths.

## Observed results

With a valid minimal safetensors model directory:
- Oversized `--gpus`: Patch 1 exposes a `ValueError`; Patch 2 exposes
  `SystemExit(1)`. The final test selects Patch 2's rejection behavior.
- Passthrough tensor parallelism: Patch 1 exposes a `ValueError` containing
  `--tensor-parallel-size (2) exceeds the number of available GPUs (1)`.
  Patch 2 returns exit code zero with the external launch sentinel installed.
  The final test selects Patch 1's constructor validation.
- Configured tensor parallelism without CUDA: Patch 1 returns exit code zero
  with the external launch sentinel installed; Patch 2 exposes `SystemExit(1)`.
  The final test selects Patch 2's unconditional device-count validation.

The external subprocess stub raises a fixed RuntimeError rather than starting
vLLM. Exit code zero in those observations is CLI behavior with that stub, not
an assertion that a real server would start successfully. All tests enter via
`lab.ilab`, exercising the Click wrapper and real project backend code.
