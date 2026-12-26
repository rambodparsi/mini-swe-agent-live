import subprocess

import pytest
import torch
from click.testing import CliRunner
from safetensors.torch import save_file

from instructlab import lab


@pytest.fixture
def serving_environment(tmp_path, monkeypatch):
    """Provide a local model, one CUDA GPU, and intercepted process launches."""
    save_file(
        {"weight": torch.zeros(1)},
        str(tmp_path / "model.safetensors"),
        metadata={"format": "pt"},
    )
    (tmp_path / "config.json").write_text(
        '{"model_type": "llama", "architectures": ["LlamaForCausalLM"]}'
    )
    (tmp_path / "tokenizer.json").write_text("{}")
    (tmp_path / "tokenizer_config.json").write_text("{}")
    calls = []

    def stop_process(*args, **kwargs):
        calls.append(kwargs.get("args", args[0] if args else []))
        raise OSError("test stopped external launch")

    monkeypatch.setattr(subprocess, "Popen", stop_process)
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)
    command = [
        "--config", "DEFAULT", "model", "serve",
        "--model-path", str(tmp_path),
        "--backend", "vllm", "--chat-template", "tokenizer",
    ]
    return command, calls


def test_wrapper_zero_gpus(serving_environment):
    """Explicit zero GPUs is forwarded as tensor parallelism only by Patch 2."""
    command, calls = serving_environment
    CliRunner().invoke(lab.ilab, command + ["--gpus", "0"])

    assert len(calls) == 1
    assert "--tensor-parallel-size" in calls[0]
    position = calls[0].index("--tensor-parallel-size")
    assert calls[0][position + 1] == "0"


def test_wrapper_excessive_tensor_parallelism(serving_environment):
    """Only Patch 1 rejects tensor parallelism exceeding the CUDA GPU count."""
    command, calls = serving_environment
    result = CliRunner().invoke(
        lab.ilab, command + ["--", "--tensor-parallel-size", "2"]
    )

    assert isinstance(result.exception, ValueError)
    assert str(result.exception).startswith(
        "--tensor-parallel-size (2) exceeds the number of available GPUs (1)."
    )
    assert calls == []
