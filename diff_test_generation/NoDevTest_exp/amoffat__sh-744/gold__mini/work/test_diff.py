import asyncio
import contextlib
import sys

import pytest
import sh


python = sh.Command(sys.executable)


def cleanup(command):
    with contextlib.suppress(sh.ErrorReturnCode, sh.TimeoutException):
        command.wait()


@pytest.mark.parametrize("exit_status", [1, 7, 34])
def test_await_return_cmd_checks_nonzero_exit(exit_status):
    async def run():
        command = python(
            "-c", "import sys; sys.exit(%d)" % exit_status,
            _async=True, _return_cmd=True,
        )
        try:
            with pytest.raises(sh.ErrorReturnCode) as caught:
                await command
            assert caught.value.exit_code == exit_status
        finally:
            cleanup(command)

    asyncio.run(run())


def test_await_return_cmd_finishes_wait_bookkeeping():
    async def run():
        command = python("-c", "pass", _async=True, _return_cmd=True)
        try:
            result = await command
            assert result is command
            assert command._waited_until_completion is True
        finally:
            cleanup(command)

    asyncio.run(run())


def test_await_return_cmd_reports_timeout():
    async def run():
        command = python(
            "-c", "import time; time.sleep(10)",
            _async=True, _return_cmd=True, _timeout=0.1,
        )
        try:
            with pytest.raises(sh.TimeoutException):
                await command
        finally:
            cleanup(command)

    asyncio.run(run())
