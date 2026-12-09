import asyncio
import sys

import pytest
import sh


@pytest.mark.parametrize('wait_result', [None, 0, 'completed'])
def test_await_return_cmd_preserves_identity_with_wrapped_wait(monkeypatch, wait_result):
    async def exercise():
        command = sh.Command(sys.executable)(
            '-c', "import sys; sys.stdout.write('done')",
            _async=True, _return_cmd=True,
        )
        original_wait = command.wait
        calls = []

        def wrapped_wait(*args, **kwargs):
            original_wait(*args, **kwargs)
            calls.append(True)
            return wait_result

        monkeypatch.setattr(command, 'wait', wrapped_wait)
        result = await asyncio.wait_for(command, timeout=10)
        assert calls
        assert result is command
        assert command.stdout == b'done'
        assert command.exit_code == 0

    asyncio.run(exercise())
