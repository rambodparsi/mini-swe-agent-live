import asyncio

import pytest
from pydantic import AnyUrl

from mcp import types
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.resources.types import FunctionResource
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents


def test_function_resource_read_explicit_item():
    """Patch 1 preserves an explicit content item instead of JSON-encoding it."""
    item = ReadResourceContents(content="explicit", mime_type="text/custom")
    resource = FunctionResource(uri=AnyUrl("test://explicit"), fn=lambda: item)
    assert asyncio.run(resource.read()) == item


def test_function_resource_read_empty_sequence():
    """Patch 1 preserves an empty content sequence instead of encoding it as JSON."""
    resource = FunctionResource(uri=AnyUrl("test://empty"), fn=lambda: [])
    assert asyncio.run(resource.read()) == []


def test_fastmcp_read_resource_plain_text_shape():
    """Patch 1 returns a single content item for ordinary text, not a list."""
    server = FastMCP("text-shape")

    @server.resource("test://text", mime_type="text/custom")
    def text():
        return "hello"

    result = asyncio.run(server.read_resource("test://text"))
    assert result == ReadResourceContents(content="hello", mime_type="text/custom")


def test_context_read_resource_binary_shape():
    """Context exposes Patch 1's single-item result for a binary resource."""
    server = FastMCP("binary-shape")

    @server.resource("test://binary", mime_type="application/octet-stream")
    def binary():
        return b"\x00\xff"

    context = Context(fastmcp=server)
    result = asyncio.run(context.read_resource("test://binary"))
    assert result == ReadResourceContents(
        content=b"\x00\xff", mime_type="application/octet-stream"
    )


def test_server_read_resource_standalone_content():
    """Patch 1 accepts a standalone content item in a low-level callback."""
    server = Server("standalone")

    @server.read_resource()
    async def read(uri):
        return ReadResourceContents(content="standalone", mime_type="text/custom")

    request = types.ReadResourceRequest(
        method="resources/read",
        params=types.ReadResourceRequestParams(uri=AnyUrl("test://standalone"))
    )
    response = asyncio.run(server.request_handlers[types.ReadResourceRequest](request))
    assert len(response.root.contents) == 1
    assert response.root.contents[0].text == "standalone"
    assert response.root.contents[0].mimeType == "text/custom"


def test_server_read_resource_legacy_warning():
    """The accepted legacy string callback emits different deprecation guidance."""
    server = Server("legacy")

    @server.read_resource()
    async def read(uri):
        return "legacy"

    request = types.ReadResourceRequest(
        method="resources/read",
        params=types.ReadResourceRequestParams(uri=AnyUrl("test://legacy"))
    )
    with pytest.warns(DeprecationWarning, match="Use an iterable of ReadResourceContents instead"):
        asyncio.run(server.request_handlers[types.ReadResourceRequest](request))
