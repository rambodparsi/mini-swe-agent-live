import pytest

from mcp import types
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents


@pytest.mark.anyio
async def test_context_read_resource_returns_contents_list():
    """Context forwards the list return shape in Patch 2 instead of a single item."""
    server = FastMCP("context-resource")

    @server.resource("test://context/data", mime_type="text/plain")
    def data() -> str:
        return "context payload"

    context = Context(fastmcp=server)
    result = await context.read_resource("test://context/data")
    assert isinstance(result, list)
    assert [(item.content, item.mime_type) for item in result] == [
        ("context payload", "text/plain")
    ]


@pytest.mark.anyio
async def test_fastmcp_read_resource_template_returns_contents_list():
    """Template reads return a list in Patch 2 rather than a single contents object."""
    server = FastMCP("template-resource")

    @server.resource("test://users/{user_id}", mime_type="text/plain")
    def user(user_id: str) -> str:
        return f"User {user_id}"

    result = await server.read_resource("test://users/alice")
    assert isinstance(result, list)
    assert [(item.content, item.mime_type) for item in result] == [
        ("User alice", "text/plain")
    ]


@pytest.mark.anyio
async def test_server_read_resource_single_contents_supported():
    """Patch 1 accepts a single ReadResourceContents where Patch 2 rejects it."""
    server = Server("single-resource")

    @server.read_resource()
    async def read(uri):
        return ReadResourceContents(content="single payload", mime_type="text/plain")

    request = types.ReadResourceRequest(
        method="resources/read",
        params=types.ReadResourceRequestParams(uri="test://single/data"),
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)
    assert isinstance(result.root, types.ReadResourceResult)
    assert len(result.root.contents) == 1
    content = result.root.contents[0]
    assert isinstance(content, types.TextResourceContents)
    assert str(content.uri) == "test://single/data"
    assert content.text == "single payload"
    assert content.mimeType == "text/plain"


@pytest.mark.anyio
async def test_server_read_resource_multipart_iterable_supported():
    """Patch 2 serializes iterable text and binary parts that Patch 1 rejects."""
    server = Server("multipart-resource")

    @server.read_resource()
    async def read(uri):
        return iter([
            ReadResourceContents(content="first part", mime_type="text/plain"),
            ReadResourceContents(content=b"\x00\xff", mime_type="application/octet-stream"),
        ])

    request = types.ReadResourceRequest(
        method="resources/read",
        params=types.ReadResourceRequestParams(uri="test://multipart/data"),
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)
    assert isinstance(result.root, types.ReadResourceResult)
    assert len(result.root.contents) == 2
    text, binary = result.root.contents
    assert isinstance(text, types.TextResourceContents)
    assert text.text == "first part"
    assert text.mimeType == "text/plain"
    assert isinstance(binary, types.BlobResourceContents)
    assert binary.blob == "AP8="
    assert binary.mimeType == "application/octet-stream"
    assert str(text.uri) == str(binary.uri) == "test://multipart/data"
