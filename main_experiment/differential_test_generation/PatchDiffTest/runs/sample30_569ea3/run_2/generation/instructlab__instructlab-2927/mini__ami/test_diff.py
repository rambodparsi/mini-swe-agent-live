"""Behavioral differences reached through the model-serve Click wrapper."""

import json
import subprocess

from click.testing import CliRunner
import torch
from safetensors.torch import save_file

from instructlab import lab


class LaunchStopped(RuntimeError):
    """Stop at the external process boundary without starting a server."""


def test_wrapper_zero_gpus_sets_tensor_parallel_size(monkeypatch, tmp_path):
    """An explicit zero GPU count is forwarded only by Patch 2."""
    for name in ["config.json", "tokenizer.json", "tokenizer_config.json",
                 "special_tokens_map.json", "generation_config.json"]:
        (tmp_path / name).write_text(json.dumps({
            "model_type": "llama", "architectures": ["LlamaForCausalLM"],
        }))
    save_file({"weight": torch.zeros(1)}, str(tmp_path / "model.safetensors"),
              metadata={"format": "pt"})
    commands = []

    def stop_launch(args, *positional, **kwargs):
        commands.append(args)
        raise LaunchStopped("server launch intercepted")

    monkeypatch.setattr(subprocess, "Popen", stop_launch)
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    result = CliRunner().invoke(
        lab.ilab,
        ["--config", "DEFAULT", "model", "serve", "--model-path", str(tmp_path),
         "--backend", "vllm", "--gpus", "0"],
    )
    assert commands, (result.output, repr(result.exception))
    command = commands[-1]
    assert "--tensor-parallel-size" in command
    assert command[command.index("--tensor-parallel-size") + 1] == "0"


def test_wrapper_rejects_tensor_parallel_size_above_gpu_count(monkeypatch, tmp_path):
    """Only Patch 1 rejects oversized tensor parallelism before process launch."""
    for name in ["config.json", "tokenizer.json", "tokenizer_config.json",
                 "special_tokens_map.json", "generation_config.json"]:
        (tmp_path / name).write_text(json.dumps({
            "model_type": "llama", "architectures": ["LlamaForCausalLM"],
        }))
    save_file({"weight": torch.zeros(1)}, str(tmp_path / "model.safetensors"),
              metadata={"format": "pt"})
    commands = []

    def stop_launch(args, *positional, **kwargs):
        commands.append(args)
        raise LaunchStopped("server launch intercepted")

    monkeypatch.setattr(subprocess, "Popen", stop_launch)
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)
    result = CliRunner().invoke(
        lab.ilab,
        ["--config", "DEFAULT", "model", "serve", "--model-path", str(tmp_path),
         "--backend", "vllm", "--", "--tensor-parallel-size", "2"],
    )
    assert not commands
    assert "--tensor-parallel-size (2) exceeds the number of available GPUs (1)" in (
        result.output + str(result.exception)
    )
