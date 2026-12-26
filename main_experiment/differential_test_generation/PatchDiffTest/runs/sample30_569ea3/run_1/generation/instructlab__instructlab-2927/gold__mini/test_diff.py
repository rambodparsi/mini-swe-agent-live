import json
import subprocess

from safetensors.torch import save_file

import torch
from instructlab import configuration, lab


def make_model(path):
    (path / "config.json").write_text(json.dumps({"model_type": "granite"}))
    tokenizer = json.dumps({"bos_token": "<s>", "eos_token": "</s>", "chat_template": "test"})
    (path / "tokenizer.json").write_text(tokenizer)
    (path / "tokenizer_config.json").write_text(tokenizer)
    save_file({"weight": torch.zeros(1)}, path / "model.safetensors")


def stop_launch(*args, **kwargs):
    raise RuntimeError("external server launch reached")


def test_wrapper_gpus_over_capacity(cli_runner, tmp_path, monkeypatch):
    """Check the rejection of an oversized explicit GPU option."""
    make_model(tmp_path)
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)
    monkeypatch.setattr(subprocess, "Popen", stop_launch)
    result = cli_runner.invoke(lab.ilab, [
        "--config", "DEFAULT", "model", "serve", "--model-path", str(tmp_path),
        "--backend", "vllm", "--gpus", "2",
    ])
    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit)


def test_wrapper_passthrough_tensor_parallel(cli_runner, tmp_path, monkeypatch):
    """Check whether tensor parallelism in passthrough arguments is validated."""
    make_model(tmp_path)
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)
    monkeypatch.setattr(subprocess, "Popen", stop_launch)
    result = cli_runner.invoke(lab.ilab, [
        "--config", "DEFAULT", "model", "serve", "--model-path", str(tmp_path),
        "--backend", "vllm", "--", "--tensor-parallel-size", "2",
    ])
    assert isinstance(result.exception, ValueError)
    assert "--tensor-parallel-size (2) exceeds the number of available GPUs (1)" in str(result.exception)


def test_wrapper_non_cuda_tensor_parallel(cli_runner, tmp_path, monkeypatch):
    """Check configured tensor parallelism when CUDA is unavailable."""
    make_model(tmp_path)
    config = configuration.get_default_config()
    config.serve.vllm.vllm_args = ["--tensor-parallel-size", "1"]
    config_path = tmp_path / "serve.yaml"
    configuration.write_config(config, str(config_path))
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 0)
    monkeypatch.setattr(subprocess, "Popen", stop_launch)
    result = cli_runner.invoke(lab.ilab, [
        "--config", str(config_path), "model", "serve", "--model-path", str(tmp_path),
        "--backend", "vllm",
    ])
    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit)
