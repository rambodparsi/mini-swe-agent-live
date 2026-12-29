# Patch differences and CLI coverage

The public `ilab model serve` command passes through the Click wrapper into
`serve_backend`. Selecting the vLLM backend then constructs `vllm.Server`.
Thus the wrapper can expose both patches' changes without directly calling
internal helpers or replacing project code.

1. Patch 2 changes `if gpus` to `if gpus is not None`. The CLI documents
   `--gpus` as a nonnegative integer, so zero is valid. With `--gpus 0`, Patch 2
   adds a tensor-parallel-size argument of zero to the backend launch command;
   Patch 1 leaves it unset (or retains an existing supplied value). A CLI call
   using zero and no explicit tensor-parallel-size should reveal this through
   the subprocess command. Replace only the external subprocess launcher so
   that no model server starts.
2. Patch 1 validates an explicitly configured tensor-parallel-size against
   `torch.cuda.device_count()` when CUDA is available. Patch 2 does not. With
   CUDA available, one GPU, and `--tensor-parallel-size 2` forwarded via the
   CLI, Patch 1 should report a validation error before launching, whereas
   Patch 2 should reach the external subprocess launcher. Mock only torch's
   hardware queries and the external process launcher.

Patch 2 also changes evaluation launch behavior, but evaluation is not on the
requested model-serve wrapper path and is outside this target's coverage.
Assertions will be checked against actual difftest results before submission.

## Observed verification

The final `difftest /work/test_diff.py` run produced:

| Test | Base | Patch 1 | Patch 2 |
| --- | --- | --- | --- |
| `test_wrapper_zero_gpus_sets_tensor_parallel_size` | fail | fail | pass |
| `test_wrapper_rejects_tensor_parallel_size_above_gpu_count` | fail | pass | fail |

For zero GPUs, Patch 2's captured subprocess argument list contains
`--tensor-parallel-size` followed by `0`; the other versions omit the option.
For an explicit size of two on one simulated GPU, Patch 1 reports the exact
GPU-count validation message without attempting subprocess launch. Patch 2
and the base reach subprocess launch instead.

The local model directory contains safetensors weights and model/tokenizer
metadata to pass real backend detection. No project implementation is mocked.
The only replacements are external CUDA hardware queries and subprocess.Popen.
Both tests invoke the public CLI and reach the requested Click wrapper.
