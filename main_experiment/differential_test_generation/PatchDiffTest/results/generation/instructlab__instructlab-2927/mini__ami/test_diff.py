import subprocess

from click.testing import CliRunner
import torch

from instructlab import lab


def run_serve(tmp_path, monkeypatch, extra):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)
    (tmp_path / "config.json").write_text('{"model_type": "llama", "architectures": ["LlamaForCausalLM"]}')
    from safetensors.torch import save_file
    save_file({"weight": torch.zeros(1)}, str(tmp_path / "model.safetensors"))
    (tmp_path / "tokenizer.json").write_text("{}")
    (tmp_path / "tokenizer_config.json").write_text("{}")
    (tmp_path / "special_tokens_map.json").write_text("{}")
    calls = []

    def stop_process(*args, **kwargs):
        calls.append((args, kwargs))
        raise OSError("TEST_SERVER_START_INTERCEPTED")

    monkeypatch.setattr(subprocess, "Popen", stop_process)
    result = CliRunner().invoke(
        lab.ilab,
        ["--config", "DEFAULT", "model", "serve", "--model-path", str(tmp_path),
         "--backend", "vllm"] + extra,
    )
    return result, calls


def test_wrapper_excess_tensor_parallel(tmp_path, monkeypatch):
    """Check the added validation of tensor parallelism against CUDA capacity."""
    result, calls = run_serve(
        tmp_path, monkeypatch, ["--", "--tensor-parallel-size", "2"]
    )
    assert isinstance(result.exception, ValueError), repr(result.exception)


def test_wrapper_zero_gpu_override(tmp_path, monkeypatch):
    """Check whether an explicit zero GPU count overrides tensor parallelism."""
    result, calls = run_serve(
        tmp_path, monkeypatch, ["--gpus", "0", "--", "--tensor-parallel-size", "1"]
    )
    command = calls[0][1]["args"]
    sizes = [command[i + 1] for i, arg in enumerate(command[:-1])
             if arg == "--tensor-parallel-size"]
    assert sizes == ["0", "1"]
