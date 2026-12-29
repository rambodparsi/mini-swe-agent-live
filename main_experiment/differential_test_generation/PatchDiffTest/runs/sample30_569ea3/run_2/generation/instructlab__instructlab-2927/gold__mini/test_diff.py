"""Behavioral differences reached through the public serving CLI."""

import json
import subprocess

from safetensors.torch import save_file

from click.testing import CliRunner
import torch

from instructlab import lab


class LaunchStopped(RuntimeError):
    """Prevent the external model server from starting."""


def stop_launch(*args, **kwargs):
    raise LaunchStopped("external server launch reached")


def invoke_serve(tmp_path, *args):
    (tmp_path / "config.json").write_text(json.dumps({"model_type": "granite"}))
    for name in ("tokenizer.json", "tokenizer_config.json"):
        (tmp_path / name).write_text(json.dumps({"chat_template": "test-template"}))
    save_file({"weight": torch.zeros(1)}, tmp_path / "model.safetensors")
    return CliRunner().invoke(
        lab.ilab,
        ["--config", "DEFAULT", "model", "serve", "--model-path", str(tmp_path),
         "--backend", "vllm", *args],
    )


def test_wrapper_excess_gpus_failure_type(monkeypatch, tmp_path):
    """Excess --gpus raises ValueError in Patch 1 rather than exiting in Patch 2."""
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)
    monkeypatch.setattr(subprocess, "Popen", stop_launch)
    result = invoke_serve(tmp_path, "--gpus", "2")
    assert isinstance(result.exception, ValueError), (result.output, result.exception)
    assert "exceeds the number of available GPUs" in str(result.exception)


def test_wrapper_passthrough_parallelism_validation(monkeypatch, tmp_path):
    """Only Patch 1 validates excess tensor parallelism supplied after --."""
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)
    monkeypatch.setattr(subprocess, "Popen", stop_launch)
    result = invoke_serve(tmp_path, "--", "--tensor-parallel-size", "2")
    assert isinstance(result.exception, ValueError), (result.output, result.exception)
    assert "exceeds the number of available GPUs" in str(result.exception)


def test_wrapper_non_cuda_delegates_validation(monkeypatch, tmp_path):
    """Patch 1 delegates non-CUDA validation while Patch 2 rejects zero GPUs."""
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 0)
    monkeypatch.setattr(subprocess, "Popen", stop_launch)
    result = invoke_serve(tmp_path, "--gpus", "1")
    assert result.exception is None, str(result.exception)
    assert result.exit_code == 0
