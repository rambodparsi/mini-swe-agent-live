import base64

import pytest
from pydantic import AnyUrl

from mcp import types
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.resources.base import Resource
from mcp.server.fastmcp.resources.types import FunctionResource
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_FunctionResource_read_explicit_item():
    """Explicit content is preserved rather than converted to JSON."""
    item = ReadResourceContents("hello", "text/markdown")
    resource = FunctionResource(uri=AnyUrl("test://single"), fn=lambda: item)
    assert await resource.read() is item


@pytest.mark.anyio
async def test_FunctionResource_read_empty_sequence():
    """An empty content sequence stays empty rather than becoming JSON text."""
    items = []
    resource = FunctionResource(uri=AnyUrl("test://empty"), fn=lambda: items)
    assert await resource.read() is items


@pytest.mark.anyio
async def test_Context_read_resource_template_sequence():
    """Context preserves explicit text/binary items returned by a template."""
    server = FastMCP("context-sequence")
    items = (
        ReadResourceContents("header", "text/markdown"),
        ReadResourceContents(b"binary payload", "application/octet-stream"),
    )

    @server.resource("test://records/{record_id}")
    def record(record_id: str):
        return items

    context = Context(fastmcp=server)
    result = await context.read_resource("test://records/42")
    assert result is items


@pytest.mark.anyio
async def test_FastMCP_read_resource_custom_explicit_content():
    """Custom Resource content is not wrapped in a second content item."""
    item = ReadResourceContents("custom", "text/markdown")

    class ExplicitResource(Resource):
        async def read(self):
            return item

    server = FastMCP("custom-resource")
    server.add_resource(ExplicitResource(uri=AnyUrl("test://custom")))
    result = await server.read_resource("test://custom")
    assert result is item


@pytest.mark.anyio
async def test_Server_read_resource_generator():
    """A one-shot iterable yields ordered text and binary protocol contents."""
    server = Server("generator")

    @server.read_resource()
    async def read(uri):
        return (item for item in (
            ReadResourceContents("first", "text/markdown"),
            ReadResourceContents(b"\x00\xff", "application/octet-stream"),
        ))

    request = types.ReadResourceRequest(
        method="resources/read", params=types.ReadResourceRequestParams(uri="test://generator")
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)
    assert result.root.contents == [
        types.TextResourceContents(uri=request.params.uri, text="first", mimeType="text/markdown"),
        types.BlobResourceContents(
            uri=request.params.uri,
            blob=base64.b64encode(b"\x00\xff").decode("ascii"),
            mimeType="application/octet-stream",
        ),
    ]


@pytest.mark.anyio
async def test_Server_read_resource_empty_iterable():
    """An empty iterable is a successful zero-content protocol response."""
    server = Server("empty")

    @server.read_resource()
    async def read(uri):
        return []

    request = types.ReadResourceRequest(
        method="resources/read", params=types.ReadResourceRequestParams(uri="test://empty")
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)
    assert result.root.contents == []


@pytest.mark.anyio
async def test_Server_read_resource_legacy_warning():
    """Legacy string results recommend iterable content in their warning."""
    server = Server("legacy")

    @server.read_resource()
    async def read(uri):
        return "legacy text"

    request = types.ReadResourceRequest(
        method="resources/read", params=types.ReadResourceRequestParams(uri="test://legacy")
    )
    with pytest.warns(DeprecationWarning) as caught:
        await server.request_handlers[types.ReadResourceRequest](request)
    assert str(caught[0].message) == (
        "Returning str or bytes from read_resource is deprecated. "
        "Use an iterable of ReadResourceContents instead."
    )
