"""Awaiting a command object must validate completion before returning it.

Patch 1 calls wait() on the return_cmd path, propagating failures to the
awaiting coroutine. Patch 2 skips wait(), silently returning failed commands.
Do not read command properties before checking the await outcome: they can
call wait() themselves and hide this distinction.
"""
import asyncio
import signal
import sys

import pytest
import sh


async def await_outcome(source, **options):
    command = sh.Command(sys.executable)(
        "-c", source, _async=True, _return_cmd=True,
        _tty_out=False, _bg_exc=False, **options
    )
    try:
        try:
            result = await command
        except sh.ErrorReturnCode as error:
            return command, None, error
        return command, result, None
    finally:
        # Reap even under Patch 2, but keep cleanup errors separate from the
        # exception (or lack of one) produced by __await__ above.
        try:
            command.wait()
        except sh.ErrorReturnCode:
            pass


@pytest.mark.parametrize("exit_code", [1, 34, 127])
def test_await_return_cmd_propagates_nonzero_exit(exit_code):
    command, result, error = asyncio.run(await_outcome(
        "import sys; sys.stdout.write('out'); sys.stderr.write('err'); "
        f"sys.exit({exit_code})"
    ))
    assert error is not None, "await returned a failed command without raising"
    assert isinstance(error, sh.ErrorReturnCode)
    assert error.exit_code == exit_code
    assert error.stdout == b"out"
    assert error.stderr == b"err"
    assert result is None


def test_await_return_cmd_validates_custom_ok_codes():
    # Even zero is an error when explicitly excluded from _ok_code.
    command, result, error = asyncio.run(await_outcome(
        "import sys; sys.exit(0)", _ok_code=[7]
    ))
    assert error is not None, "await ignored the configured acceptable exits"
    assert error.exit_code == 0
    assert result is None


def test_await_return_cmd_propagates_signal():
    command, result, error = asyncio.run(await_outcome(
        "import os, signal; os.kill(os.getpid(), signal.SIGTERM)"
    ))
    assert error is not None, "await silently returned a signal-killed command"
    assert isinstance(error, sh.SignalException)
    assert error.exit_code == -signal.SIGTERM
    assert result is None


@pytest.mark.parametrize("exit_code", [0, 7])
def test_accepted_exit_returns_same_command(exit_code):
    command, result, error = asyncio.run(await_outcome(
        f"import sys; sys.exit({exit_code})", _ok_code=[0, 7]
    ))
    assert error is None
    assert result is command


def test_string_return_still_validates_exit():
    async def run():
        try:
            await sh.Command(sys.executable)(
                "-c", "import sys; sys.exit(34)",
                _async=True, _return_cmd=False, _bg_exc=False,
            )
        except sh.ErrorReturnCode as error:
            return error.exit_code
        return None

    assert asyncio.run(run()) == 34
