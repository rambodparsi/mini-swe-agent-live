from unittest.mock import MagicMock, patch

from openai import Stream
from openai.types.chat import ChatCompletionChunk

from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret


def stream_reply(deltas):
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
    chunks.append(ChatCompletionChunk(
        id="chatcmpl-test", created=1700000000, model="gpt-4o-mini",
        object="chat.completion.chunk",
        choices=[{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
    ))
    stream = MagicMock(spec=Stream)
    stream.__iter__.return_value = iter(chunks)
    generator = OpenAIChatGenerator(
        api_key=Secret.from_token("test-api-key"), streaming_callback=lambda chunk: None
    )
    with patch("openai.resources.chat.completions.Completions.create", return_value=stream):
        return generator.run([ChatMessage.from_user("Check the weather")])["replies"][0]


def test_run_convert_streaming_chunks_to_chat_message_fragmented_name():
    """Name fragments are concatenated in Patch 2 but replaced in Patch 1."""
    reply = stream_reply([
        {"content": "Checking.", "tool_calls": [{"index": 0, "id": "call_1", "type": "function",
          "function": {"name": "get_", "arguments": '{"city":'}}]},
        {"tool_calls": [{"index": 0, "function": {"name": "weather", "arguments": '"Paris"}'}}]},
    ])
    assert reply.tool_calls[0].tool_name == "get_weather"


def test_run_convert_streaming_chunks_to_chat_message_repeated_id():
    """A repeated ID resets arguments only in Patch 1."""
    reply = stream_reply([
        {"content": "Checking.", "tool_calls": [{"index": 0, "id": "call_1", "type": "function",
          "function": {"name": "get_weather", "arguments": '{"city":'}}]},
        {"tool_calls": [{"index": 0, "id": "call_1", "type": "function",
          "function": {"arguments": '"Paris"}'}}]},
    ])
    assert len(reply.tool_calls) == 1


def test_run_convert_streaming_chunks_to_chat_message_tool_only_text():
    """A tool-only reply has absent text in Patch 2 versus empty text in Patch 1."""
    reply = stream_reply([
        {"tool_calls": [{"index": 0, "id": "call_1", "type": "function",
          "function": {"name": "get_weather", "arguments": '{"city":"Paris"}'}}]},
    ])
    assert reply.text is None
