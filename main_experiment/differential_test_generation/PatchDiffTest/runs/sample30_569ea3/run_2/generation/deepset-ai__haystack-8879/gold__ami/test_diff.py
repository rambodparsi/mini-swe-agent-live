"""Behavioral differences in streamed chat completion assembly."""
from unittest.mock import MagicMock

from openai import Stream
from openai.types.chat import ChatCompletionChunk

from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret


def streamed_reply(monkeypatch, deltas):
    chunks = [
        ChatCompletionChunk(
            id="chatcmpl-fixed",
            model="gpt-4o-mini",
            object="chat.completion.chunk",
            created=1700000000,
            choices=[{"index": 0, "delta": delta, "finish_reason": None}],
        )
        for delta in deltas
    ]
    chunks.append(ChatCompletionChunk(
        id="chatcmpl-fixed", model="gpt-4o-mini",
        object="chat.completion.chunk", created=1700000000,
        choices=[{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
    ))
    stream = MagicMock(spec=Stream)
    stream.__iter__.return_value = iter(chunks)
    monkeypatch.setattr(
        "openai.resources.chat.completions.Completions.create",
        lambda *args, **kwargs: stream,
    )
    generator = OpenAIChatGenerator(
        api_key=Secret.from_token("test-api-key"),
        streaming_callback=lambda chunk: None,
    )
    return generator.run([ChatMessage.from_user("Check the weather")])["replies"][0]


def test_run_convert_streaming_chunks_to_chat_message_fragmented_name(monkeypatch):
    """Name fragments are appended in Patch 2 but replaced in Patch 1."""
    reply = streamed_reply(monkeypatch, [
        {"content": "Checking.", "tool_calls": [{
            "index": 0, "id": "call_1", "type": "function",
            "function": {"name": "get_", "arguments": '{"city":'},
        }]},
        {"tool_calls": [{"index": 0, "function": {
            "name": "weather", "arguments": '"Paris"}',
        }}]},
    ])
    assert [call.tool_name for call in reply.tool_calls] == ["get_weather"]


def test_run_convert_streaming_chunks_to_chat_message_repeated_id(monkeypatch):
    """Repeating an ID preserves partial arguments only in Patch 2."""
    reply = streamed_reply(monkeypatch, [
        {"content": "Checking.", "tool_calls": [{
            "index": 0, "id": "call_1", "type": "function",
            "function": {"name": "get_weather", "arguments": '{"city":'},
        }]},
        {"tool_calls": [{"index": 0, "id": "call_1", "function": {
            "arguments": '"Paris"}',
        }}]},
    ])
    assert [call.arguments for call in reply.tool_calls] == [{"city": "Paris"}]


def test_run_convert_streaming_chunks_to_chat_message_tool_only_text(monkeypatch):
    """A tool-only reply has absent text in Patch 2 versus empty text in Patch 1."""
    reply = streamed_reply(monkeypatch, [
        {"tool_calls": [{
            "index": 0, "id": "call_1", "type": "function",
            "function": {"name": "get_weather", "arguments": '{"city":"Paris"}'},
        }]},
    ])
    assert reply.text is None
