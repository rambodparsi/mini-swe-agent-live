# Behavioral analysis

The public `ilab model serve` command passes through the clickext wrapper to
`serve_backend`. Both patches use that route; the changes to evaluation in
Patch 1 are not exercised by this target.

1. Explicit zero GPUs: Patch 1 handles every non-None GPU count, including
   zero, and adds `--tensor-parallel-size 0`. Patch 2 treats zero as false,
   instead using the configured tensor-parallel arguments without adding zero.
   Input: `model serve --backend vllm --gpus 0`, without configured TP args.
   Observe the external server command if accessible without starting a server.
2. Positive GPU request exceeding hardware: Patch 1 forwards the requested
   count without querying hardware. Patch 2 queries torch.cuda.device_count
   and exits with status 1 before server construction when the count is too
   large. Input: `--gpus 2` with simulated availability of one GPU.
3. Configured TP count exceeding hardware with no explicit GPU request:
   Patch 1 leaves the configured arguments alone. Patch 2 parses the configured
   TP count and exits with status 1 if it exceeds availability. Input: a config
   file with serve.vllm.vllm_args containing `--tensor-parallel-size`, `2`, no
   --gpus, and one available GPU. CLI passthrough arguments are appended after
   this check and therefore are not equivalent to configured arguments.

Tests must not replace project functions. Hardware enumeration and external
process creation may be replaced to simulate hardware and prevent real model
serving. The CLI result, diagnostics, and external launch arguments are public
observations. Runtime probes will establish which observations are practical.

## Observed results

The final difftest run confirmed three independent distinguishing tests:

- `test_wrapper_forwards_zero_gpus`: passes Patch 1, fails Patch 2. The external
  vLLM process command includes `--tensor-parallel-size 0` only with Patch 1.
- `test_wrapper_rejects_excess_gpus`: passes Patch 2, fails Patch 1. Patch 2
  returns CLI status 1 with SystemExit and the available-GPU diagnostic;
  Patch 1 reaches the external-launch stub and returns CLI status 0.
- `test_wrapper_rejects_configured_excess_parallelism`: passes Patch 2, fails
  Patch 1. A public configuration object is serialized with write_config;
  Patch 2 returns status 1 with SystemExit and the invalid-TP diagnostic,
  while Patch 1 continues to the launch stub and returns status 0.

The fixture generates local tokenizer metadata and a tiny valid safetensors
file, allowing real backend selection without replacing project code. Only
third-party CUDA enumeration and standard-library subprocess.Popen are
replaced. No actual model process is started. Assertions use CLI results and
external process arguments; no private project implementation is accessed.
