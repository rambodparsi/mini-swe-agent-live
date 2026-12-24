"""Public streaming regression tests for tool-call accumulation."""
import json

import httpx

from haystack.components.generators.chat.openai import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage, ToolCall
from haystack.utils import Secret


def stream_reply(monkeypatch, deltas):
    events = []
    for delta in deltas:
        events.append({
            "id": "chatcmpl-fixed", "object": "chat.completion.chunk",
            "created": 1700000000, "model": "gpt-4o-mini",
            "choices": [{"index": 0, "delta": {"tool_calls": [delta]}, "finish_reason": None}],
        })
    events.append({
        "id": "chatcmpl-fixed", "object": "chat.completion.chunk",
        "created": 1700000000, "model": "gpt-4o-mini",
        "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
    })
    body = "".join("data: " + json.dumps(event) + "\n\n" for event in events)
    body += "data: [DONE]\n\n"

    def send(client, request, **kwargs):
        return httpx.Response(
            200, headers={"content-type": "text/event-stream"},
            content=body.encode(), request=request,
        )

    monkeypatch.setattr(httpx.Client, "send", send)
    generator = OpenAIChatGenerator(
        api_key=Secret.from_token("test-key"), streaming_callback=lambda chunk: None,
    )
    return generator.run([ChatMessage.from_user("Check London's weather.")])["replies"][0]


def test_run_convert_streaming_chunks_to_chat_message_repeated_id(monkeypatch):
    """A repeated ID preserves the existing function name and arguments only in Patch 2."""
    reply = stream_reply(monkeypatch, [
        {"index": 0, "id": "call_weather", "type": "function",
         "function": {"name": "get_weather", "arguments": '{"city":"London"}'}},
        {"index": 0, "id": "call_weather"},
    ])
    assert reply.tool_calls == [
        ToolCall(tool_name="get_weather", arguments={"city": "London"}, id="call_weather")
    ]


def test_run_convert_streaming_chunks_to_chat_message_missing_id(monkeypatch):
    """An omitted tool-call ID becomes None in Patch 2 instead of an empty string."""
    reply = stream_reply(monkeypatch, [
        {"index": 0, "type": "function",
         "function": {"name": "get_weather", "arguments": '{"city":"London"}'}},
    ])
    assert reply.tool_calls == [
        ToolCall(tool_name="get_weather", arguments={"city": "London"}, id=None)
    ]
