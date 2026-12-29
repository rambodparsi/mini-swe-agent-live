"""Behavioral distinctions in resource return-value handling."""

import base64

import pytest
from pydantic import AnyUrl

from mcp import types
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_context_read_resource_returns_collection():
    """Patch 2 propagates a collection rather than a single record through Context."""
    server = FastMCP("context-resources")

    @server.resource("test://context-data")
    def context_data() -> str:
        return "context payload"

    context = Context(fastmcp=server)
    result = await context.read_resource("test://context-data")
    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0].content == "context payload"
    assert result[0].mime_type == "text/plain"


@pytest.mark.anyio
async def test_fastmcp_read_resource_binary_collection():
    """Patch 2 wraps a successful binary FastMCP read in a list of records."""
    server = FastMCP("binary-resources")

    @server.resource("test://binary-data", mime_type="application/octet-stream")
    def binary_data() -> bytes:
        return b"\x00\xffpayload"

    result = await server.read_resource(AnyUrl("test://binary-data"))
    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0].content == b"\x00\xffpayload"
    assert result[0].mime_type == "application/octet-stream"


@pytest.mark.anyio
async def test_server_read_resource_accepts_single_record():
    """Patch 1 accepts a callback returning a single ReadResourceContents record."""
    server = Server("single-resource")

    @server.read_resource()
    async def read(uri: AnyUrl):
        return ReadResourceContents(content="single payload", mime_type="text/custom")

    request = types.ReadResourceRequest(
        method="resources/read",
        params=types.ReadResourceRequestParams(uri=AnyUrl("test://single")),
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)
    assert result.root.contents == [
        types.TextResourceContents(
            uri=AnyUrl("test://single"), mimeType="text/custom", text="single payload"
        )
    ]


@pytest.mark.anyio
async def test_server_read_resource_accepts_multipart_generator():
    """Patch 2 serializes an iterable's text and binary records in order."""
    server = Server("multipart-resource")

    @server.read_resource()
    async def read(uri: AnyUrl):
        return (
            record
            for record in (
                ReadResourceContents(content="first", mime_type="text/custom"),
                ReadResourceContents(content=b"\x00\xff", mime_type="image/png"),
            )
        )

    request = types.ReadResourceRequest(
        method="resources/read",
        params=types.ReadResourceRequestParams(uri=AnyUrl("test://multipart")),
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)
    assert result.root.contents == [
        types.TextResourceContents(
            uri=AnyUrl("test://multipart"), mimeType="text/custom", text="first"
        ),
        types.BlobResourceContents(
            uri=AnyUrl("test://multipart"),
            mimeType="image/png",
            blob=base64.b64encode(b"\x00\xff").decode("ascii"),
        ),
    ]
