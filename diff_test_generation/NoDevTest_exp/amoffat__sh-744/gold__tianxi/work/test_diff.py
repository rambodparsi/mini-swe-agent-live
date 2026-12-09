import asyncio
import signal
import sys

import pytest
import sh


def launch(source, **kwargs):
    return sh.Command(sys.executable)(
        '-c', source, _async=True, _return_cmd=True, **kwargs
    )


@pytest.mark.parametrize('status', [1, 7, 34])
def test_await_return_cmd_raises_nonzero_exit(status):
    async def run():
        cmd = launch('import sys; sys.exit(%d)' % status)
        with pytest.raises(sh.ErrorReturnCode) as caught:
            await asyncio.wait_for(cmd, timeout=10)
        assert caught.value.exit_code == status

    asyncio.run(run())


def test_await_return_cmd_raises_signal_error():
    async def run():
        cmd = launch('import os, signal; os.kill(os.getpid(), signal.SIGTERM)')
        with pytest.raises(sh.SignalException) as caught:
            await asyncio.wait_for(cmd, timeout=10)
        assert caught.value.exit_code == -signal.SIGTERM

    asyncio.run(run())


def test_await_return_cmd_raises_command_timeout():
    async def run():
        cmd = launch('import time; time.sleep(30)', _timeout=0.2)
        with pytest.raises(sh.TimeoutException):
            await asyncio.wait_for(cmd, timeout=10)

    asyncio.run(run())


@pytest.mark.parametrize('status', [0, 7])
def test_await_return_cmd_finishes_wait_bookkeeping(status):
    async def run():
        cmd = launch('import sys; sys.exit(%d)' % status, _ok_code=[0, 7])
        result = await asyncio.wait_for(cmd, timeout=10)
        assert result is cmd
        # Inspect before accessing stdout/exit_code, which would call wait().
        assert cmd._waited_until_completion is True

    asyncio.run(run())
