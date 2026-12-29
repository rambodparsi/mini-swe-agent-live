import pytest
from pydantic import AnyUrl

from mcp import types
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.resources.types import FunctionResource
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents


@pytest.mark.anyio
async def test_function_resource_read_preserves_explicit_item():
    """An explicit content item is preserved instead of JSON-serialized."""
    item = ReadResourceContents(content="hello", mime_type="text/markdown")
    resource = FunctionResource(uri=AnyUrl("test://explicit"), fn=lambda: item)
    assert await resource.read() is item


@pytest.mark.anyio
async def test_function_resource_read_empty_sequence():
    """An empty content sequence remains a sequence rather than JSON text."""
    resource = FunctionResource(uri=AnyUrl("test://empty"), fn=lambda: ())
    assert await resource.read() == ()


@pytest.mark.anyio
async def test_context_read_resource_preserves_multipart_metadata():
    """Context forwards explicit multipart content without collapsing MIME types."""
    server = FastMCP("context-test")
    parts = (
        ReadResourceContents(content="heading", mime_type="text/markdown"),
        ReadResourceContents(content=b"binary", mime_type="application/octet-stream"),
    )

    @server.resource("test://multipart")
    def multipart():
        return parts

    context = Context(fastmcp=server)
    assert await context.read_resource("test://multipart") == parts


@pytest.mark.anyio
async def test_fastmcp_read_resource_plain_text_return_shape():
    """Plain resource content returns one content object rather than a list."""
    server = FastMCP("plain-test")

    @server.resource("test://plain", mime_type="text/markdown")
    def plain():
        return "# hello"

    result = await server.read_resource("test://plain")
    assert isinstance(result, ReadResourceContents)
    assert result.content == "# hello"
    assert result.mime_type == "text/markdown"


@pytest.mark.anyio
async def test_server_read_resource_single_binary_item():
    """A low-level handler may return one explicit binary content object."""
    server = Server("binary-test")

    @server.read_resource()
    async def read(uri):
        return ReadResourceContents(content=b"\x00\xff", mime_type="image/png")

    request = types.ReadResourceRequest(
        method="resources/read", params=types.ReadResourceRequestParams(uri=AnyUrl("test://binary"))
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)
    assert len(result.root.contents) == 1
    assert result.root.contents[0].blob == "AP8="
    assert result.root.contents[0].mimeType == "image/png"


@pytest.mark.anyio
async def test_server_read_resource_legacy_warning_guidance():
    """Legacy primitive content gets Patch 1's iterable migration guidance."""
    server = Server("legacy-test")

    @server.read_resource()
    async def read(uri):
        return b"legacy"

    request = types.ReadResourceRequest(
        method="resources/read", params=types.ReadResourceRequestParams(uri=AnyUrl("test://legacy"))
    )
    with pytest.warns(DeprecationWarning) as captured:
        await server.request_handlers[types.ReadResourceRequest](request)
    assert str(captured[0].message) == (
        "Returning str or bytes from read_resource is deprecated. "
        "Use an iterable of ReadResourceContents instead."
    )
