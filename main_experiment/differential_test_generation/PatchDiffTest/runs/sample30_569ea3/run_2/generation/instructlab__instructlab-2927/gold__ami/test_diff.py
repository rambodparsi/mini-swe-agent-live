"""CLI-level behavioral differences between the serving patches."""
import json
import subprocess

import pytest
import torch
from safetensors.torch import save_file

from instructlab import lab
from instructlab.configuration import get_default_config, write_config


@pytest.fixture
def serve_cli(tmp_path, cli_runner, monkeypatch):
    model = tmp_path / "model"
    model.mkdir()
    save_file({"weight": torch.zeros(1)}, model / "model.safetensors")
    (model / "config.json").write_text(json.dumps({"model_type": "granite"}))
    for name in ("tokenizer.json", "tokenizer_config.json"):
        (model / name).write_text(json.dumps({"chat_template": "test-template"}))
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)
    commands = []

    def capture_process(*args, **kwargs):
        commands.append(list(kwargs["args"] if "args" in kwargs else args[0]))
        raise RuntimeError("Test stopped external server launch")

    monkeypatch.setattr(subprocess, "Popen", capture_process)

    def invoke(gpu_options=(), vllm_args=()):
        config = get_default_config()
        config.serve.vllm.vllm_args = list(vllm_args)
        config.serve.vllm.gpus = None
        config_path = tmp_path / "config.yaml"
        write_config(config, str(config_path))
        result = cli_runner.invoke(
            lab.ilab,
            ["--config", str(config_path), "model", "serve",
             "--model-path", str(model), "--backend", "vllm",
             "--chat-template", "tokenizer", *gpu_options],
        )
        return result, commands

    return invoke


def test_wrapper_zero_gpus_forwarded(serve_cli):
    """Patch 1 forwards an explicit zero GPU count to the server command."""
    result, commands = serve_cli(["--gpus", "0"])
    assert len(commands) == 1, (result.output, repr(result.exception))
    assert "--tensor-parallel-size" in commands[0]
    index = commands[0].index("--tensor-parallel-size")
    assert commands[0][index + 1] == "0"


def test_wrapper_explicit_gpus_above_hardware(serve_cli):
    """Patch 1 launches despite an explicit GPU count above available hardware."""
    result, commands = serve_cli(["--gpus", "2"])
    assert len(commands) == 1, (result.output, repr(result.exception))
    assert "--tensor-parallel-size" in commands[0]
    index = commands[0].index("--tensor-parallel-size")
    assert commands[0][index + 1] == "2"


def test_wrapper_config_parallelism_above_hardware(serve_cli):
    """Patch 2 rejects oversized configured parallelism when GPUs are omitted."""
    result, commands = serve_cli(vllm_args=["--tensor-parallel-size", "2"])
    assert result.exit_code == 1, (result.output, repr(result.exception))
    assert isinstance(result.exception, SystemExit)
    assert commands == []
