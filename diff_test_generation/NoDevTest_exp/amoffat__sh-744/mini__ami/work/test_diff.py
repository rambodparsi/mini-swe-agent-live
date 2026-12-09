import asyncio
import sys

import pytest
import sh


@pytest.mark.parametrize("exit_status", [0, 7, 34])
def test_return_cmd_await_does_not_implicitly_wait(exit_status):
    async def exercise():
        command = sh.Command(sys.executable)(
            "-c", "import sys; sys.exit(%d)" % exit_status,
            _async=True,
            _return_cmd=True,
        )
        try:
            error = None
            result = None
            try:
                result = await command
            except sh.ErrorReturnCode as exc:
                error = exc
            waited = command._waited_until_completion
            return result is command, error, waited
        finally:
            # Reap the process even when awaiting deliberately skips wait().
            try:
                command.wait()
            except sh.ErrorReturnCode:
                pass

    same_command, error, waited = asyncio.run(exercise())
    assert error is None
    assert same_command
    assert waited is False
