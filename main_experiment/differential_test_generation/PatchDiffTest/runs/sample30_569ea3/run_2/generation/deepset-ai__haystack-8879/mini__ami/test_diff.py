from unittest.mock import MagicMock

from openai import Stream
from openai.resources.chat.completions import Completions
from openai.types.chat import ChatCompletionChunk

from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret


def streamed_reply(monkeypatch, deltas):
    chunks = [
        ChatCompletionChunk(
            id="completion-test",
            model="gpt-4o-mini",
            object="chat.completion.chunk",
            created=1700000000,
            choices=[{
                "index": 0,
                "delta": {"tool_calls": [delta]},
                "finish_reason": None,
            }],
        )
        for delta in deltas
    ]
    chunks.append(ChatCompletionChunk(
        id="completion-test", model="gpt-4o-mini",
        object="chat.completion.chunk", created=1700000000,
        choices=[{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
    ))
    stream = MagicMock(spec=Stream)
    stream.__iter__.return_value = iter(chunks)
    monkeypatch.setattr(Completions, "create", lambda *args, **kwargs: stream)
    generator = OpenAIChatGenerator(
        api_key=Secret.from_token("test-api-key"), streaming_callback=lambda chunk: None
    )
    return generator.run([ChatMessage.from_user("Check the weather.")])["replies"][0]


def test_run_convert_streaming_chunks_to_chat_message_repeated_id(monkeypatch):
    """A repeated ID either resets or preserves earlier argument fragments."""
    reply = streamed_reply(monkeypatch, [
        {"index": 0, "id": "call_1", "type": "function",
         "function": {"name": "weather", "arguments": '{"city":'}},
        {"index": 0, "id": "call_1", "type": "function",
         "function": {"arguments": '"Paris"}'}},
    ])
    assert [(call.tool_name, call.arguments, call.id) for call in reply.tool_calls] == [
        ("weather", {"city": "Paris"}, "call_1")
    ]


def test_run_convert_streaming_chunks_to_chat_message_absent_id(monkeypatch):
    """An omitted ID becomes either an empty string or None on the final tool call."""
    reply = streamed_reply(monkeypatch, [
        {"index": 0, "type": "function",
         "function": {"name": "weather", "arguments": '{"city":"Paris"}'}},
    ])
    assert [call.id for call in reply.tool_calls] == [None]
