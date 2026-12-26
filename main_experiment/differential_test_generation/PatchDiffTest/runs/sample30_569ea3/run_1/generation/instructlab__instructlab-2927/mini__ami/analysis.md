# Behavioral differences and test plan

The public `ilab model serve` command passes through the Click `wrapper` and calls `serve_backend`. The vLLM branch constructs a `vllm.Server`, so both modified locations are reachable through this command.

* Explicit zero GPUs: Patch 1 retains the truthiness check, so `--gpus 0` does not override tensor-parallel arguments. Patch 2 checks for `None`, so zero is forwarded as `--tensor-parallel-size 0`. A CLI invocation with a vLLM backend and `--gpus 0` can reveal the difference in the external server launch command.
* Excessive tensor parallelism on CUDA: Patch 1 raises `ValueError` during server construction when a supplied tensor-parallel size exceeds the CUDA device count. Patch 2 does not add this validation. A CLI invocation supplying `--tensor-parallel-size 2` with CUDA reporting one GPU can reveal whether launching the external server is attempted.

Tests will use the real CLI and project serving code. Only external hardware queries and process creation will be replaced, avoiding real GPU requirements and server startup. The separate change in evaluation is outside the requested target.

## Observed results

The CLI accepts `--gpus 0` (its help documents a nonnegative integer range). The local model fixture contains safetensors weights, model configuration, and tokenizer configuration files accepted by the public model-format validator. Tokenizer chat-template mode avoids loading a template.

`difftest /work/test_diff.py` confirms:

| Test | Patch 1 | Patch 2 |
| --- | --- | --- |
| `test_wrapper_zero_gpus` | Fails: launch arguments omit tensor parallelism | Passes: launch arguments contain `--tensor-parallel-size 0` |
| `test_wrapper_excessive_tensor_parallelism` | Passes: `ValueError` reports two requested GPUs versus one available, with no process launch | Fails: attempts external server launch without that validation exception |

The external process stub records launch arguments and raises `OSError` to prevent starting a server. The serving code handles that launch error; the tests distinguish argument forwarding and prelaunch validation rather than asserting successful server startup. No project code is replaced, and no private project API or source inspection is used by the tests. The final run reported two differentiating tests and no validity warnings.
