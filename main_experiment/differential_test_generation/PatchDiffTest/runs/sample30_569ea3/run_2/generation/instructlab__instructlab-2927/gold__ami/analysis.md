# Behavioral analysis

The target is the `display_params` wrapper in clickext.py, reached through
`lab.ilab model serve`. With no parameter-display flags it delegates to the
serve command, which passes the resolved GPU option and config to serve_backend.
Thus differences in serve_backend are observable through the wrapped CLI.

Patch 1 changes the GPU condition from truthiness to a None check. An explicit
`--gpus 0` therefore appends `--tensor-parallel-size 0`; Patch 2 retains the
truthiness check and does not append it. Use an empty vllm_args configuration
and one simulated available GPU to observe the outgoing server command.

Patch 2 additionally queries torch.cuda.device_count and rejects an explicit
positive --gpus value above that count. Patch 1 forwards it unconditionally.
Use --gpus 2 with one available GPU to distinguish launch from rejection.

When gpus is None, Patch 2 parses the configured tensor-parallel-size and
rejects it if larger than the available GPU count. Patch 1 leaves it untouched
and launches. Use config vllm_args=['--tensor-parallel-size', '2'], no --gpus,
and one available GPU. This exercises the separate config-validation branch.

The evaluation launch_server change in Patch 1 is not reached by model serve
and is not independently tested here. Invalid or missing tensor-parallel-size
values in Patch 2 merely generate a warning/default zero and do not provide a
separate launch/rejection difference for this target.

Tests will use the public CLI and public config factory/writer, real small
safetensors model files, and a tokenizer chat-template selection. Only external
interfaces are replaced: torch's hardware count and subprocess.Popen. Capturing
and interrupting Popen avoids a live server or network access without replacing
any project code. Each invocation receives fresh config and model files.
