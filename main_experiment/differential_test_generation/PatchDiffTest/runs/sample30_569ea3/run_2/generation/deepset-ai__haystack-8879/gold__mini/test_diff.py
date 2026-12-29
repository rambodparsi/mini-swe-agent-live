from unittest.mock import MagicMock, patch

from openai import Stream
from openai.types.chat import ChatCompletionChunk

from haystack.components.generators.chat.openai import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret


def stream_reply(deltas):
    chunks = [
        ChatCompletionChunk(
            id="chatcmpl-test", created=1234567890, model="gpt-4",
            object="chat.completion.chunk",
            choices=[{"index": 0, "delta": delta, "finish_reason": None}],
        )
        for delta in deltas
    ]
    chunks.append(ChatCompletionChunk(
        id="chatcmpl-test", created=1234567890, model="gpt-4",
        object="chat.completion.chunk",
        choices=[{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
    ))
    response = MagicMock(spec=Stream)
    response.__iter__.return_value = iter(chunks)
    with patch("openai.resources.chat.completions.Completions.create", return_value=response):
        generator = OpenAIChatGenerator(
            api_key=Secret.from_token("test-api-key"), streaming_callback=lambda chunk: None
        )
        return generator.run([ChatMessage.from_user("Check the weather.")])["replies"][0]


def test_run_convert_streaming_chunks_to_chat_message_fragmented_name():
    """Check concatenation rather than replacement of tool name fragments."""
    reply = stream_reply([
        {"content": "Checking.", "tool_calls": [{"index": 0, "id": "call_1", "type": "function",
           "function": {"name": "get_", "arguments": '{"city":'}}]},
        {"tool_calls": [{"index": 0, "function": {"name": "weather", "arguments": '"Paris"}'}}]},
    ])
    assert reply.tool_calls[0].tool_name == "get_weather"


def test_run_convert_streaming_chunks_to_chat_message_missing_id():
    """Check the public tool-call ID when no stream delta supplies one."""
    reply = stream_reply([
        {"content": "Checking.", "tool_calls": [{"index": 0, "type": "function",
           "function": {"name": "get_weather", "arguments": '{}'}}]},
    ])
    assert reply.tool_calls[0].id == ""


def test_run_convert_streaming_chunks_to_chat_message_tool_only_text():
    """Check whether a tool-only stream has None or empty-string text."""
    reply = stream_reply([
        {"tool_calls": [{"index": 0, "id": "call_1", "type": "function",
           "function": {"name": "get_weather", "arguments": '{}'}}]},
    ])
    assert reply.text is None
