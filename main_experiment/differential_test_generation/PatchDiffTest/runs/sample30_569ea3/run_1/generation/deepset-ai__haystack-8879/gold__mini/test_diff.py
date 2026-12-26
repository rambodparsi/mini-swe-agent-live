"""Public streaming API tests covering the streaming-chunk converter as well."""
from unittest.mock import MagicMock, patch

from openai import Stream
from openai.types.chat import ChatCompletionChunk

from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret


def stream_reply(deltas):
    chunks = [
        ChatCompletionChunk(
            id="chatcmpl-fixed",
            created=1234567890,
            model="gpt-4",
            object="chat.completion.chunk",
            choices=[{
                "index": 0,
                "delta": delta,
                "finish_reason": "tool_calls" if index == len(deltas) - 1 else None,
            }],
        )
        for index, delta in enumerate(deltas)
    ]
    stream = MagicMock(spec=Stream)
    stream.__iter__.return_value = iter(chunks)
    with patch("openai.resources.chat.completions.Completions.create", return_value=stream):
        generator = OpenAIChatGenerator(
            api_key=Secret.from_token("test-api-key"),
            streaming_callback=lambda chunk: None,
        )
        return generator.run([ChatMessage.from_user("Check the weather")])["replies"][0]


def test_run_convert_streaming_chunks_to_chat_message_fragmented_name():
    """Distinguish concatenated tool-name fragments from last-fragment replacement."""
    reply = stream_reply([
        {"content": "Checking.", "tool_calls": [{
            "index": 0, "id": "call_weather", "type": "function",
            "function": {"name": "get_", "arguments": '{"city":'},
        }]},
        {"tool_calls": [{
            "index": 0,
            "function": {"name": "weather", "arguments": '"Paris"}'},
        }]},
    ])
    assert reply.tool_calls[0].tool_name == "get_weather"


def test_run_convert_streaming_chunks_to_chat_message_missing_id():
    """Distinguish None from an empty string when no tool-call ID arrives."""
    reply = stream_reply([
        {"content": "Checking.", "tool_calls": [{
            "index": 0, "type": "function",
            "function": {"name": "get_weather", "arguments": '{"city":"Paris"}'},
        }]},
    ])
    assert reply.tool_calls[0].id == ""


def test_run_convert_streaming_chunks_to_chat_message_tool_only_text():
    """Distinguish empty text from absent text in a tool-only response."""
    reply = stream_reply([
        {"tool_calls": [{
            "index": 0, "id": "call_weather", "type": "function",
            "function": {"name": "get_weather", "arguments": '{"city":"Paris"}'},
        }]},
    ])
    assert reply.text is None
