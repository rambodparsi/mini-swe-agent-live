"""Public streaming API coverage for tool-call aggregation differences."""
from unittest.mock import MagicMock, patch

from openai import Stream
from openai.types.chat import ChatCompletionChunk
from haystack.components.generators.chat.openai import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret


def streamed_reply(deltas):
    chunks = [
        ChatCompletionChunk(
            id="chatcmpl-test", created=1234567890,
            model="gpt-4", object="chat.completion.chunk",
            choices=[{
                "index": 0,
                "delta": {"tool_calls": [delta]},
                "finish_reason": None,
            }],
        )
        for delta in deltas
    ]
    chunks.append(ChatCompletionChunk(
        id="chatcmpl-test", created=1234567890,
        model="gpt-4", object="chat.completion.chunk",
        choices=[{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
    ))
    stream = MagicMock(spec=Stream)
    stream.__iter__.return_value = iter(chunks)
    with patch("openai.resources.chat.completions.Completions.create", return_value=stream):
        generator = OpenAIChatGenerator(
            api_key=Secret.from_token("test-key"), streaming_callback=lambda chunk: None
        )
        return generator.run([ChatMessage.from_user("Check the weather")])["replies"][0]


def test_run_convert_streaming_chunks_to_chat_message_repeated_id_fragments():
    """Repeated IDs preserve argument fragments only in Patch 2."""
    reply = streamed_reply([
        {"index": 0, "id": "call_1", "type": "function",
         "function": {"name": "weather", "arguments": '{"city":'}},
        {"index": 0, "id": "call_1", "type": "function",
         "function": {"name": "weather", "arguments": '"Paris"}'}},
    ])
    assert [(call.id, call.tool_name, call.arguments) for call in reply.tool_calls] == [
        ("call_1", "weather", {"city": "Paris"})
    ]


def test_run_convert_streaming_chunks_to_chat_message_missing_id():
    """An omitted tool-call ID remains None only in Patch 2."""
    reply = streamed_reply([
        {"index": 0, "type": "function",
         "function": {"name": "weather", "arguments": '{"city":"Paris"}'}},
    ])
    assert [(call.id, call.tool_name, call.arguments) for call in reply.tool_calls] == [
        (None, "weather", {"city": "Paris"})
    ]
