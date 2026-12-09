"""Awaiting a command should finalize it, including checking its exit status.

Patch 1 returns the object without wait(); Patch 2 calls wait(), which still
returns that object but also reports failures and finalizes completion state.
"""
import asyncio
import sys

import pytest
import sh


@pytest.mark.parametrize("status", [1, 34, 127])
def test_await_return_cmd_reports_nonzero_exit(status):
    async def run():
        command = sh.Command(sys.executable)(
            "-c", f"import sys; sys.exit({status})",
            _async=True, _return_cmd=True,
        )
        caught = None
        result = None
        try:
            try:
                result = await command
            except sh.ErrorReturnCode as error:
                caught = error
            # Do not access stdout or exit_code here: those properties call
            # wait() themselves and would hide the missing wait in Patch 1.
            assert isinstance(caught, sh.ErrorReturnCode)
            assert caught.exit_code == status
            assert result is None
        finally:
            try:
                command.wait()
            except sh.ErrorReturnCode:
                pass

    asyncio.run(run())


@pytest.mark.parametrize("status", [0, 34])
def test_await_return_cmd_finalizes_accepted_exit(status):
    async def run():
        command = sh.Command(sys.executable)(
            "-c", f"import sys; sys.exit({status})",
            _async=True, _return_cmd=True, _ok_code=[0, 34],
        )
        try:
            result = await command
            assert result is command
            # Merely receiving the output-complete event is not equivalent to
            # RunningCommand.wait() completing its finalization.
            assert command._waited_until_completion is True
        finally:
            command.wait()

    asyncio.run(run())


def test_await_string_result_still_checks_exit_status():
    # Control: both patches retain str(self), which already calls wait().
    async def run():
        command = sh.Command(sys.executable)(
            "-c", "import sys; sys.exit(34)",
            _async=True, _return_cmd=False,
        )
        caught = None
        try:
            try:
                await command
            except sh.ErrorReturnCode as error:
                caught = error
            assert isinstance(caught, sh.ErrorReturnCode)
            assert caught.exit_code == 34
        finally:
            try:
                command.wait()
            except sh.ErrorReturnCode:
                pass

    asyncio.run(run())
