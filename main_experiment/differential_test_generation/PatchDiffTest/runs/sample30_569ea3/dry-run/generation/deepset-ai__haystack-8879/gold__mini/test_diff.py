from unittest.mock import MagicMock

from openai import Stream
from openai.resources.chat.completions import Completions
from openai.types.chat import ChatCompletionChunk

from haystack.components.generators.chat.openai import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret


def streamed_reply(monkeypatch, deltas):
    chunks = [
        ChatCompletionChunk(
            id="chatcmpl-diff",
            model="gpt-4o-mini",
            object="chat.completion.chunk",
            created=1700000000,
            choices=[{
                "index": 0,
                "delta": delta,
                "finish_reason": "tool_calls" if i == len(deltas) - 1 else None,
            }],
        )
        for i, delta in enumerate(deltas)
    ]
    stream = MagicMock(spec=Stream)
    stream.__iter__.return_value = iter(chunks)
    monkeypatch.setattr(Completions, "create", lambda *args, **kwargs: stream)
    generator = OpenAIChatGenerator(
        api_key=Secret.from_token("test-api-key"),
        streaming_callback=lambda chunk: None,
    )
    return generator.run([ChatMessage.from_user("Check the weather.")])["replies"][0]


def test_run_convert_streaming_chunks_to_chat_message_fragmented_name(monkeypatch):
    """Distinguish concatenation from replacement of streamed function names."""
    reply = streamed_reply(monkeypatch, [
        {"content": "Checking.", "tool_calls": [{
            "index": 0, "id": "call_1", "type": "function",
            "function": {"name": "get_", "arguments": '{"city":'},
        }]},
        {"tool_calls": [{
            "index": 0,
            "function": {"name": "weather", "arguments": '"Paris"}'},
        }]},
    ])
    assert reply.tool_calls[0].tool_name == "get_weather"


def test_run_convert_streaming_chunks_to_chat_message_missing_id(monkeypatch):
    """Distinguish None from empty-string IDs when no delta supplies an ID."""
    reply = streamed_reply(monkeypatch, [
        {"content": "Checking.", "tool_calls": [{
            "index": 0, "type": "function",
            "function": {"name": "get_weather", "arguments": '{}'},
        }]},
    ])
    assert reply.tool_calls[0].id == ""


def test_run_convert_streaming_chunks_to_chat_message_tool_only_text(monkeypatch):
    """Distinguish absent text from empty text in a tool-only streaming reply."""
    reply = streamed_reply(monkeypatch, [
        {"tool_calls": [{
            "index": 0, "id": "call_1", "type": "function",
            "function": {"name": "get_weather", "arguments": '{}'},
        }]},
    ])
    assert reply.text is None
