"""Awaiting output completion must also validate process completion.

Patch 1 calls wait() when _return_cmd=True, so it checks exit status and
marks the command as waited. Patch 2 returns the object without either step.
Cleanup waits explicitly, but only after recording the await-time behavior.
"""

import asyncio
import sys

import pytest
import sh


@pytest.mark.parametrize("exit_code", [1, 34, 73])
@pytest.mark.parametrize("return_cmd", [True, False])
def test_await_propagates_exit_status(exit_code, return_cmd):
    async def scenario():
        command = sh.Command(sys.executable)(
            "-c",
            "import sys; sys.stdout.write('output'); sys.stderr.write('error'); "
            f"sys.exit({exit_code})",
            _async=True,
            _return_cmd=return_cmd,
        )
        observed = None
        try:
            try:
                await command
            except sh.ErrorReturnCode as exc:
                observed = exc
        finally:
            # Patch 2 defers the error until this explicit cleanup wait.
            try:
                command.wait()
            except sh.ErrorReturnCode:
                pass
        assert isinstance(observed, sh.ErrorReturnCode)
        assert observed.exit_code == exit_code
        assert observed.stdout == b"output"
        assert observed.stderr == b"error"

    asyncio.run(scenario())


def test_await_return_cmd_finalizes_successful_command():
    async def scenario():
        command = sh.Command(sys.executable)(
            "-c", "pass", _async=True, _return_cmd=True
        )
        try:
            result = await command
            # Record before any stdout/exit_code access can implicitly wait.
            waited_when_await_returned = command._waited_until_completion
        finally:
            command.wait()
        assert result is command
        assert waited_when_await_returned is True

    asyncio.run(scenario())


def test_await_without_return_cmd_still_returns_text():
    async def scenario():
        command = sh.Command(sys.executable)(
            "-c", "import sys; sys.stdout.write('hello')",
            _async=True, _return_cmd=False,
        )
        try:
            result = await command
        finally:
            command.wait()
        assert isinstance(result, str)
        assert result == "hello"

    asyncio.run(scenario())
