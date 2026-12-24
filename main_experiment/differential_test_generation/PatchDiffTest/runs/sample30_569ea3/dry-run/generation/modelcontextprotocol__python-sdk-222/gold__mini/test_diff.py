"""Behavioral differences in the resource-reading public interfaces."""

import asyncio

from pydantic import AnyUrl

from mcp import types
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.resources.base import Resource
from mcp.server.fastmcp.resources.types import FunctionResource
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents


def test_FunctionResource_read_explicit_binary_sequence():
    """Patch 1 preserves explicit content sequences instead of JSON-encoding them."""
    items = (
        ReadResourceContents(content="hello", mime_type="text/custom"),
        ReadResourceContents(content=b"\x00\xff", mime_type="application/octet-stream"),
    )
    resource = FunctionResource(
        uri=AnyUrl("test://data"), name="data", fn=lambda: items
    )

    result = asyncio.run(resource.read())

    assert result == items


def test_FastMCP_read_resource_plain_text_shape():
    """Patch 1 returns a single item for plain text rather than a singleton list."""
    app = FastMCP("plain-resource")

    @app.resource("test://plain")
    def plain() -> str:
        return "plain text"

    result = asyncio.run(app.read_resource("test://plain"))

    assert isinstance(result, ReadResourceContents)


def test_Context_read_resource_preserves_explicit_item():
    """Patch 1 passes a custom resource's explicit item through Context unchanged."""
    item = ReadResourceContents(content="hello", mime_type="text/custom")

    class ExplicitResource(Resource):
        async def read(self) -> ReadResourceContents:
            return item

    app = FastMCP("context-resource")
    app.add_resource(
        ExplicitResource(uri=AnyUrl("test://explicit"), name="explicit")
    )
    context = Context(fastmcp=app)

    result = asyncio.run(context.read_resource("test://explicit"))

    assert result is item


def test_Server_read_resource_accepts_single_explicit_item():
    """Patch 1 converts a single explicit item while Patch 2 rejects it."""
    server = Server("single-resource")

    @server.read_resource()
    async def read(uri: AnyUrl) -> ReadResourceContents:
        return ReadResourceContents(content="hello", mime_type="text/custom")

    request = types.ReadResourceRequest(
        method="resources/read",
        params=types.ReadResourceRequestParams(uri=AnyUrl("test://explicit")),
    )
    result = asyncio.run(server.request_handlers[types.ReadResourceRequest](request))

    assert [(content.text, content.mimeType) for content in result.root.contents] == [
        ("hello", "text/custom")
    ]
