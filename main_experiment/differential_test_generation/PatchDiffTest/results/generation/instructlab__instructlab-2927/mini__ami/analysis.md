# Behavioral differences and test plan

The target wrapper is exercised by invoking the public `ilab model serve` CLI with Click's CliRunner. The supplied call traces show that it dispatches to `serve_backend`, which chooses the vLLM backend and constructs its Server.

1. Patch 1 adds Server-construction validation for an explicit `--tensor-parallel-size` when torch reports CUDA available. A requested size larger than the available device count raises ValueError before starting a server. Patch 2 has no such validation. Input: a local model directory, vLLM backend, and `--tensor-parallel-size 2`, with the external torch CUDA API reporting one device. Prevent actual server startup by intercepting the external subprocess API and observe CLI exceptions/output.
2. Patch 2 changes the GPU override condition from truthiness to non-None. An explicitly provided zero should therefore replace/add `--tensor-parallel-size 0`, whereas Patch 1 leaves an existing tensor-parallel setting unchanged. Input: `--gpus 0` with an existing `--tensor-parallel-size 1`; observe the command sent to the external subprocess API, or the public override warning. No project code will be replaced.

Patch 2's evaluate.launch_server change is not reached by this serve CLI target and is not independently tested.

The final assertions will be based on observed difftest outcomes. Tests will use isolated local directories and intercepted external subprocess/CUDA dependencies, without reading project implementation files or accessing private APIs.

## Observed results

The model fixture needs tokenizer files as well as a valid safetensors file to pass backend detection. It uses the layout documented in README.md; no model is loaded because the external process launcher is intercepted.

- `test_wrapper_excess_tensor_parallel`: requesting size 2 with CUDA reporting one device produces a ValueError under Patch 1. Patch 2 reaches the intercepted subprocess launcher instead. This test passes only under Patch 1.
- `test_wrapper_zero_gpu_override`: with `--gpus 0` and pass-through `--tensor-parallel-size 1`, Patch 1 sends only tensor-parallel size 1 to the external command. Patch 2 sends sizes 0 and 1, in that order. In particular, the pass-through argument is distinct from a configured vllm_args value: the override adds size 0 before the pass-through argument rather than replacing it. This test passes only under Patch 2.

Final difftest result: both tests distinguish the patches; neither passes on the base commit. No project code is mocked. Only the external torch.cuda device-query API and subprocess.Popen are replaced.
