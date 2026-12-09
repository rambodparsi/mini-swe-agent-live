"""Await must validate completion even when returning a RunningCommand.

Patch 1 calls wait() in the return-command branch and raises execution errors.
Patch 2 skips wait(), so awaiting a failed command incorrectly succeeds.
No output/exit-code property is read before the assertion: those properties
would themselves call wait() and conceal the difference being tested.
"""

import asyncio
import signal
import sys

import pytest
import sh


async def observe_await(source, **options):
    command = sh.Command(sys.executable)(
        "-c", source, _async=True, _return_cmd=True, **options
    )
    try:
        try:
            result = await command
        except (sh.ErrorReturnCode, sh.TimeoutException) as error:
            return command, None, error
        return command, result, None
    finally:
        # Patch 2 still needs explicit cleanup/validation. Errors raised here
        # must not be mistaken for errors raised by the await expression.
        try:
            command.wait()
        except (sh.ErrorReturnCode, sh.TimeoutException):
            pass


@pytest.mark.parametrize("exit_code", [1, 7, 34])
def test_await_return_command_raises_for_nonzero_exit(exit_code):
    _, _, error = asyncio.run(observe_await(
        "import sys; sys.stdout.write('partial output'); "
        "sys.stderr.write('failure detail'); sys.exit(%d)" % exit_code
    ))
    assert isinstance(error, sh.ErrorReturnCode)
    assert error.exit_code == exit_code
    assert error.stdout == b"partial output"
    assert error.stderr == b"failure detail"


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGKILL])
def test_await_return_command_raises_for_signal(sig):
    _, _, error = asyncio.run(observe_await(
        "import os; os.kill(os.getpid(), %d)" % sig
    ))
    assert isinstance(error, sh.SignalException)
    assert error.exit_code == -sig


def test_await_return_command_raises_for_timeout():
    _, _, error = asyncio.run(observe_await(
        "import time; time.sleep(10)", _timeout=0.2
    ))
    assert isinstance(error, sh.TimeoutException)


@pytest.mark.parametrize("exit_code", [0, 7])
def test_success_and_explicitly_allowed_status_return_same_command(exit_code):
    command, result, error = asyncio.run(observe_await(
        "import sys; sys.stdout.write('ok'); sys.exit(%d)" % exit_code,
        _ok_code=[0, 7],
    ))
    assert error is None
    assert result is command
    assert command.stdout == b"ok"


def test_string_return_mode_still_raises():
    async def run():
        command = sh.Command(sys.executable)(
            "-c", "raise SystemExit(34)", _async=True, _return_cmd=False
        )
        try:
            await command
        except sh.ErrorReturnCode as error:
            return error
        return None

    error = asyncio.run(run())
    assert isinstance(error, sh.ErrorReturnCode)
    assert error.exit_code == 34
