import asyncio

import pytest
from sh import RunningCommand


class AwaitableCommand:
    __await__ = RunningCommand.__await__

    def __init__(self, return_cmd):
        self.call_args = {"return_cmd": return_cmd}
        self.aio_output_complete = asyncio.Event()
        self.string_calls = 0

    def __str__(self):
        self.string_calls += 1
        return "command output"


@pytest.mark.parametrize("return_cmd", [True, False, 1, 0, "yes", "", None])
def test_await_return_value(return_cmd):
    async def scenario():
        command = AwaitableCommand(return_cmd)
        command.aio_output_complete.set()
        result = await command
        if return_cmd:
            assert result is command
            assert command.string_calls == 0
        else:
            assert result == "command output"
            assert command.string_calls == 1

    asyncio.run(scenario())


@pytest.mark.parametrize("return_cmd", [True, False])
def test_await_waits_for_completion(return_cmd):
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
            assert result == "command output"
            assert command.string_calls == 1

    asyncio.run(scenario())
