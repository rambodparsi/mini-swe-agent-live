"""Awaiting a customized command must return the command, not wait's result.

The standard wait() returns self, masking the distinction between the patches.
These subclasses still perform the real wait and exit-code checking, but return
another value. Patch 1 leaks that value; Patch 2 explicitly returns self.
"""

import asyncio
import sys

import pytest
import sh


@pytest.mark.parametrize("wait_result", [None, 0, "finished", object()])
def test_await_returns_command_independently_of_wait_result(wait_result):
    calls = []

    class CustomRunningCommand(sh.RunningCommand):
        def wait(self, timeout=None):
            super().wait(timeout=timeout)
            calls.append(self)
            return wait_result

    class CustomCommand(sh.Command):
        RunningCommandCls = CustomRunningCommand

    async def exercise():
        command = CustomCommand(sys.executable)(
            "-c", "import sys; sys.stdout.write('payload')",
            _async=True, _return_cmd=True, _tty_out=False,
        )
        result = await command
        assert len(calls) == 1
        assert calls[0] is command
        assert result is command
        assert result.stdout == b"payload"
        assert result.exit_code == 0
        # A completed command remains the same awaitable object on reuse.
        assert await command is command

    asyncio.run(exercise())
