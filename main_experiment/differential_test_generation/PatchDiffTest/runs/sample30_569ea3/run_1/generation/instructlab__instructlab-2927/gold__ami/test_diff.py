import json
import subprocess

import torch
import yaml
from instructlab import lab
from safetensors.torch import save_file


def invoke_serve(cli_runner, tmp_path, monkeypatch, *, gpus=None, parallel=None):
    model = tmp_path / "model"
    model.mkdir()
    (model / "config.json").write_text(json.dumps({"model_type": "granite"}))
    for filename in ("tokenizer.json", "tokenizer_config.json"):
        (model / filename).write_text(json.dumps({"chat_template": "test-chat-template"}))
    save_file({"weight": torch.zeros(1)}, model / "model.safetensors")
    config = {"version": "1.0.0", "serve": {"vllm": {"vllm_args": []}}}
    if parallel is not None:
        config["serve"]["vllm"]["vllm_args"] = ["--tensor-parallel-size", str(parallel)]
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config))
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)

    def stop_process(*args, **kwargs):
        raise RuntimeError("external server launch intercepted")

    monkeypatch.setattr(subprocess, "Popen", stop_process)
    args = ["--config", str(config_path), "model", "serve", "--model-path", str(model), "--backend", "vllm"]
    if gpus is not None:
        args += ["--gpus", str(gpus)]
    result = cli_runner.invoke(lab.ilab, args)
    return result


def test_wrapper_explicit_excess_gpus(cli_runner, tmp_path, monkeypatch):
    """Patch 2 rejects an explicit GPU request above hardware availability."""
    result = invoke_serve(cli_runner, tmp_path, monkeypatch, gpus=2)
    assert "Specified --gpus value (2) exceeds available GPUs (1)." in result.output, result.output


def test_wrapper_configured_excess_parallelism(cli_runner, tmp_path, monkeypatch):
    """Patch 2 validates configured tensor parallelism when GPUs are omitted."""
    result = invoke_serve(cli_runner, tmp_path, monkeypatch, parallel=2)
    assert "Invalid --tensor-parallel-size (2) value." in result.output, result.output


def test_wrapper_zero_gpu_override(cli_runner, tmp_path, monkeypatch):
    """Patch 1 treats zero GPUs as an explicit tensor-parallel override."""
    result = invoke_serve(cli_runner, tmp_path, monkeypatch, gpus=0, parallel=1)
    assert "Using value of the --gpus flag." in result.output, result.output
