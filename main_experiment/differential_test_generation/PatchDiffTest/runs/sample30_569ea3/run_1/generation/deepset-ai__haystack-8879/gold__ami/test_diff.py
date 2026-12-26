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
            id="chatcmpl-test",
            created=1700000000,
            model="gpt-4o-mini",
            object="chat.completion.chunk",
            choices=[{"index": 0, "delta": delta, "finish_reason": None}],
        )
        for delta in deltas
    ]
    chunks.append(
        ChatCompletionChunk(
            id="chatcmpl-test",
            created=1700000000,
            model="gpt-4o-mini",
            object="chat.completion.chunk",
            choices=[{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
        )
    )
    stream = MagicMock(spec=Stream)
    stream.__iter__.return_value = iter(chunks)
    monkeypatch.setattr(Completions, "create", lambda *args, **kwargs: stream)
    generator = OpenAIChatGenerator(
        api_key=Secret.from_token("test-api-key"), streaming_callback=lambda chunk: None
    )
    return generator.run([ChatMessage.from_user("Check the weather.")])["replies"][0]


def test_run_convert_streaming_chunks_to_chat_message_fragmented_name(monkeypatch):
    """Distinguish concatenated function names from replacement by the last fragment."""
    reply = streamed_reply(monkeypatch, [
        {"content": "Working", "tool_calls": [{"index": 0, "id": "call_1", "type": "function", "function": {"name": "get_", "arguments": '{"city":"Paris"}'}}]},
        {"tool_calls": [{"index": 0, "function": {"name": "weather"}}]},
    ])
    assert [call.tool_name for call in reply.tool_calls] == ["get_weather"]


def test_run_convert_streaming_chunks_to_chat_message_repeated_id(monkeypatch):
    """Distinguish retaining argument fragments from resetting them on repeated IDs."""
    reply = streamed_reply(monkeypatch, [
        {"content": "Working", "tool_calls": [{"index": 0, "id": "call_1", "type": "function", "function": {"name": "get_weather", "arguments": '{"city":'}}]},
        {"tool_calls": [{"index": 0, "id": "call_1", "function": {"arguments": '"Paris"}'}}]},
    ])
    assert [call.arguments for call in reply.tool_calls] == [{"city": "Paris"}]


def test_run_convert_streaming_chunks_to_chat_message_tool_only_text(monkeypatch):
    """Distinguish absent text from an empty text block in a tool-only response."""
    reply = streamed_reply(monkeypatch, [
        {"tool_calls": [{"index": 0, "id": "call_1", "type": "function", "function": {"name": "get_weather", "arguments": '{"city":"Paris"}'}}]},
    ])
    assert reply.text is None
