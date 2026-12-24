"""Public CLI regressions distinguishing the two GPU validation patches."""
import json
import subprocess

from click.testing import CliRunner
import pytest
from safetensors.torch import save_file
import torch

from instructlab import lab


@pytest.fixture
def local_model(tmp_path, monkeypatch):
    save_file(
        {'weight': torch.zeros(1)},
        str(tmp_path / 'model.safetensors'),
        metadata={'format': 'pt'},
    )
    (tmp_path / 'config.json').write_text(json.dumps({
        'model_type': 'llama', 'architectures': ['LlamaForCausalLM'],
    }))
    for name in ['tokenizer.json', 'tokenizer_config.json',
                 'special_tokens_map.json', 'generation_config.json']:
        (tmp_path / name).write_text('{}')

    def stop_launch(*args, **kwargs):
        raise RuntimeError('external launch reached')

    monkeypatch.setattr(subprocess, 'Popen', stop_launch)
    return tmp_path


def invoke_serve(model, *extra):
    return CliRunner().invoke(lab.ilab, [
        '--config', 'DEFAULT', 'model', 'serve',
        '--model-path', str(model), '--backend', 'vllm', *extra,
    ])


def test_wrapper_gpu_overcommit(monkeypatch, local_model):
    """Explicit GPU overcommit raises ValueError rather than SystemExit."""
    monkeypatch.setattr(torch.cuda, 'is_available', lambda: True)
    monkeypatch.setattr(torch.cuda, 'device_count', lambda: 1)
    result = invoke_serve(local_model, '--gpus', '2')
    assert isinstance(result.exception, ValueError), result.output
    assert '--tensor-parallel-size (2) exceeds' in str(result.exception)


def test_wrapper_passthrough_overcommit(monkeypatch, local_model):
    """Early validation misses tensor parallelism supplied as passthrough args."""
    monkeypatch.setattr(torch.cuda, 'is_available', lambda: True)
    monkeypatch.setattr(torch.cuda, 'device_count', lambda: 1)
    result = invoke_serve(local_model, '--', '--tensor-parallel-size', '2')
    assert result.exit_code == 0, result.output


def test_wrapper_without_cuda(monkeypatch, local_model):
    """Constructor validation skips GPU limits when CUDA is unavailable."""
    monkeypatch.setattr(torch.cuda, 'is_available', lambda: False)
    monkeypatch.setattr(torch.cuda, 'device_count', lambda: 0)
    result = invoke_serve(local_model, '--gpus', '1')
    assert result.exit_code == 0, result.output
