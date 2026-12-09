"""Behavioral checks for RunningCommand.__await__.

Both patches have identical control flow: the truthy branch returns immediately,
so adding an else to the string-conversion branch cannot change behavior.
These tests exercise the actual method with controlled completion and output.
"""

import asyncio

import pytest
import sh


class AwaitableCommand:
    __await__ = sh.RunningCommand.__await__

    def __init__(self, return_cmd):
        self.call_args = {"return_cmd": return_cmd}
        self.aio_output_complete = asyncio.Event()
        self.string_calls = 0

    def __str__(self):
        self.string_calls += 1
        return "command output\n"


@pytest.mark.parametrize("return_cmd", [True, 1, "enabled", False, 0, None, ""])
def test_await_result_and_conversion(return_cmd):
    async def scenario():
        command = AwaitableCommand(return_cmd)
        command.aio_output_complete.set()
        result = await command
        if return_cmd:
            assert result is command
            assert command.string_calls == 0
        else:
            assert type(result) is str
            assert result == "command output\n"
            assert command.string_calls == 1

    asyncio.run(scenario())


@pytest.mark.parametrize("return_cmd", [True, False])
def test_waits_for_output_before_returning(return_cmd):
    async def scenario():
        command = AwaitableCommand(return_cmd)

        async def consume():
            return await command

        task = asyncio.create_task(consume())
        await asyncio.sleep(0)
        assert not task.done()
        assert command.string_calls == 0
        command.aio_output_complete.set()
        result = await task
        if return_cmd:
            assert result is command
            assert command.string_calls == 0
        else:
            assert result == "command output\n"
            assert command.string_calls == 1

    asyncio.run(scenario())
