"""Awaiting a command object must still perform completion/error handling."""
import asyncio
import signal
import sys

import pytest
import sh


def cleanup(command):
    # Patch 2 leaves status checking to the caller. Reap it even on assertion failure.
    try:
        command.wait()
    except (sh.ErrorReturnCode, sh.TimeoutException):
        pass


@pytest.mark.parametrize("code", [1, 7, 34, 127])
def test_await_return_cmd_raises_nonzero_exit(code):
    async def run():
        command = sh.Command(sys.executable)(
            "-c", "import sys; sys.exit(%d)" % code,
            _async=True, _return_cmd=True,
        )
        try:
            with pytest.raises(sh.ErrorReturnCode) as caught:
                await command
            assert caught.value.exit_code == code
        finally:
            cleanup(command)

    asyncio.run(run())


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGKILL])
def test_await_return_cmd_raises_signal(sig):
    async def run():
        command = sh.Command(sys.executable)(
            "-c", "import os; os.kill(os.getpid(), %d)" % sig,
            _async=True, _return_cmd=True,
        )
        try:
            with pytest.raises(sh.SignalException) as caught:
                await command
            assert caught.value.exit_code == -sig
        finally:
            cleanup(command)

    asyncio.run(run())


def test_await_return_cmd_raises_timeout():
    async def run():
        command = sh.Command(sys.executable)(
            "-c", "import time; time.sleep(30)",
            _async=True, _return_cmd=True, _timeout=0.2,
        )
        try:
            with pytest.raises(sh.TimeoutException):
                await command
        finally:
            cleanup(command)

    asyncio.run(run())


@pytest.mark.parametrize("code,ok_codes", [(0, [0]), (7, [0, 7])])
def test_await_return_cmd_finalizes_successful_command(code, ok_codes):
    async def run():
        command = sh.Command(sys.executable)(
            "-c", "import sys; sys.exit(%d)" % code,
            _async=True, _return_cmd=True, _ok_code=ok_codes,
        )
        try:
            result = await command
            assert result is command
            # Do not read exit_code/stdout: those properties call wait themselves.
            assert command._waited_until_completion is True
        finally:
            cleanup(command)

    asyncio.run(run())
