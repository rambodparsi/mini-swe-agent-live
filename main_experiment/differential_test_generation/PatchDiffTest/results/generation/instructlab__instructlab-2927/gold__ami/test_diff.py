"""Public CLI coverage for the serving wrapper's GPU handling."""
import json
import subprocess

import pytest
import torch
from click.testing import CliRunner
from safetensors.torch import save_file
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from transformers import PreTrainedTokenizerFast

from instructlab import configuration, lab


@pytest.fixture
def model_dir(tmp_path):
    model = tmp_path / "model"
    model.mkdir()
    (model / "config.json").write_text(json.dumps({"model_type": "llama"}))
    PreTrainedTokenizerFast(
        tokenizer_object=Tokenizer(WordLevel({"[UNK]": 0}, unk_token="[UNK]")),
        unk_token="[UNK]",
    ).save_pretrained(model)
    save_file({"weight": torch.zeros(1)}, str(model / "model.safetensors"))
    return model


@pytest.fixture
def launches(monkeypatch):
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)
    calls = []

    def stop_launch(args, *other_args, **kwargs):
        calls.append(args)
        raise RuntimeError("external server launch reached")

    monkeypatch.setattr(subprocess, "Popen", stop_launch)
    return calls


def test_wrapper_rejects_excess_gpus(model_dir, launches):
    """Patch 2 rejects an explicit GPU request exceeding available hardware."""
    result = CliRunner().invoke(lab.ilab, [
        "--config", "DEFAULT", "model", "serve", "--model-path", str(model_dir),
        "--backend", "vllm", "--gpus", "2",
    ])
    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), repr(result.exception)
    assert "exceeds available GPUs (1)" in result.output


def test_wrapper_forwards_zero_gpus(model_dir, launches):
    """Patch 1 forwards explicit zero GPUs as tensor parallel size zero."""
    result = CliRunner().invoke(lab.ilab, [
        "--config", "DEFAULT", "model", "serve", "--model-path", str(model_dir),
        "--backend", "vllm", "--gpus", "0",
    ])
    assert launches, (result.output, result.exception)
    command = launches[0]
    assert "--tensor-parallel-size" in command, command
    assert command[command.index("--tensor-parallel-size") + 1] == "0"


def test_wrapper_rejects_configured_excess_parallelism(tmp_path, model_dir, launches):
    """Patch 2 validates configured tensor parallelism without an explicit GPU count."""
    config = configuration.get_default_config()
    config.serve.vllm.vllm_args = ["--tensor-parallel-size", "2"]
    config_path = tmp_path / "serve.yaml"
    configuration.write_config(config, str(config_path))
    result = CliRunner().invoke(lab.ilab, [
        "--config", str(config_path), "model", "serve", "--model-path", str(model_dir),
        "--backend", "vllm",
    ])
    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), repr(result.exception)
    assert "Invalid --tensor-parallel-size (2) value" in result.output
