"""Behavioral differences in explicit resource-content handling."""

import asyncio

from pydantic import AnyUrl

import mcp.types as types
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.resources import FunctionResource, Resource
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents


def test_FunctionResource_read_explicit_binary_item():
    """Explicit binary items bypass JSON serialization only in Patch 1."""
    item = ReadResourceContents(b"\x00\xff", "application/octet-stream")
    resource = FunctionResource(uri=AnyUrl("test://function"), fn=lambda: item)

    result = asyncio.run(resource.read())

    assert result == item


def test_FunctionResource_read_empty_sequence():
    """An empty content sequence stays a sequence rather than JSON text in Patch 1."""
    resource = FunctionResource(uri=AnyUrl("test://function"), fn=lambda: [])

    result = asyncio.run(resource.read())

    assert result == []


def test_Context_read_resource_explicit_tuple():
    """Context preserves an explicit multi-item tuple instead of a JSON wrapper in Patch 1."""
    app = FastMCP("context-resource-test")
    items = (
        ReadResourceContents("hello", "text/custom"),
        ReadResourceContents(b"abc", "application/octet-stream"),
    )

    @app.resource("test://tuple")
    def collection():
        return items

    result = asyncio.run(Context(fastmcp=app).read_resource("test://tuple"))

    assert result is items


def test_FastMCP_read_resource_custom_explicit_item():
    """Custom Resource output is passed through instead of nested in Patch 1."""
    item = ReadResourceContents(b"\x00\xff", "application/octet-stream")

    class ExplicitResource(Resource):
        async def read(self):
            return item

    app = FastMCP("custom-resource-test")
    app.add_resource(ExplicitResource(uri=AnyUrl("test://explicit")))

    result = asyncio.run(app.read_resource("test://explicit"))

    assert result is item


def test_Server_read_resource_generator():
    """Low-level reads accept and encode a generator of mixed content only in Patch 1."""
    server = Server("generator-resource-test")

    @server.read_resource()
    async def read(uri):
        return (
            item
            for item in (
                ReadResourceContents("hello", "text/custom"),
                ReadResourceContents(b"\x00\xff", "application/octet-stream"),
            )
        )

    request = types.ReadResourceRequest(
        method="resources/read",
        params=types.ReadResourceRequestParams(uri=AnyUrl("test://lowlevel")),
    )
    result = asyncio.run(server.request_handlers[types.ReadResourceRequest](request))

    assert [
        (str(item.uri), item.mimeType, getattr(item, "text", None), getattr(item, "blob", None))
        for item in result.root.contents
    ] == [
        ("test://lowlevel", "text/custom", "hello", None),
        ("test://lowlevel", "application/octet-stream", None, "AP8="),
    ]


def test_Server_read_resource_empty_iterable():
    """An empty iterable becomes zero wire contents rather than an error in Patch 1."""
    server = Server("empty-resource-test")

    @server.read_resource()
    async def read(uri):
        return ()

    request = types.ReadResourceRequest(
        method="resources/read",
        params=types.ReadResourceRequestParams(uri=AnyUrl("test://lowlevel")),
    )
    result = asyncio.run(server.request_handlers[types.ReadResourceRequest](request))

    assert result.root.contents == []
